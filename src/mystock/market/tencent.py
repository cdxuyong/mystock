"""Tencent quote endpoint adapter."""
import re
from datetime import datetime
from typing import Iterable

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from mystock.models import StockQuote

BASE_URL = "https://qt.gtimg.cn/q="
_MIN_FIELDS = 50
_LINE_RE = re.compile(r"""v_([a-zA-Z0-9]+)=["'](.*?)["']""")

class TencentQuoteClient:
    def __init__(self, timeout: float = 10.0, session=None):
        self.timeout = timeout
        self.session = session or requests.Session()
        if session is None:
            retry = Retry(total=2, connect=2, read=2, backoff_factor=0.4,
                          status_forcelist=(429, 500, 502, 503, 504),
                          allowed_methods=frozenset(["GET"]))
            self.session.mount("https://", HTTPAdapter(max_retries=retry))
            self.session.mount("http://", HTTPAdapter(max_retries=retry))
        self.session.headers.update({"User-Agent": "Mozilla/5.0 mystock/0.1"})

    @staticmethod
    def parse_line(line: str, collected_at: str | None = None) -> StockQuote:
        match = _LINE_RE.search(line.strip())
        if not match:
            raise ValueError("行情响应格式不正确：未找到 v_code 数据")
        code, payload = match.groups()
        parts = payload.split("~")
        if len(parts) < _MIN_FIELDS:
            raise ValueError(f"行情字段不足：期望至少 {_MIN_FIELDS} 项，实际 {len(parts)} 项")
        value = lambda index: parts[index].strip()
        return StockQuote(
            code=value(2) or code, name=value(1), latest_price=value(3),
            previous_close=value(4), open_price=value(5), volume_lots=value(6),
            bid1_price=value(9), bid1_volume=value(10),
            ask1_price=value(19), ask1_volume=value(20),
            quote_time=value(30), change=value(31),
            change_percent=value(32), high=value(33), low=value(34),
            turnover_raw=value(37),
            collected_at=collected_at or datetime.now().astimezone().isoformat(timespec="seconds"),
        )

    def fetch_many(self, codes: Iterable[str], batch_size: int = 80) -> list[StockQuote]:
        normalized = [code.strip() for code in codes if code and code.strip()]
        if not normalized:
            return []
        if batch_size < 1:
            raise ValueError("batch_size 必须大于 0")
        quotes = []
        for offset in range(0, len(normalized), batch_size):
            batch = normalized[offset:offset + batch_size]
            response = self.session.get(BASE_URL + ",".join(batch), timeout=self.timeout)
            response.raise_for_status()
            response.encoding = "gbk"
            for line in response.text.split(";"):
                if not line.strip():
                    continue
                try:
                    quotes.append(self.parse_line(line))
                except ValueError:
                    continue
        return quotes

    def fetch_one(self, code: str) -> StockQuote | None:
        quotes = self.fetch_many([code])
        return quotes[0] if quotes else None
