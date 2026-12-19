"""Canonical data models used by the collector."""
from dataclasses import asdict, dataclass

@dataclass(frozen=True)
class StockQuote:
    """Normalized Tencent quote snapshot; numeric values remain source strings."""
    code: str
    name: str
    latest_price: str
    previous_close: str
    open_price: str
    volume_lots: str
    bid1_price: str
    bid1_volume: str
    ask1_price: str
    ask1_volume: str
    quote_time: str
    change: str
    change_percent: str
    high: str
    low: str
    turnover_raw: str
    source: str = "tencent"
    collected_at: str = ""

    def as_dict(self) -> dict:
        return asdict(self)
