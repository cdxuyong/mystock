"""Small fault-isolated collection service."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol
from mystock.models import StockQuote

class QuoteClient(Protocol):
    def fetch_many(self, codes: list[str], batch_size: int = 80) -> list[StockQuote]: ...

@dataclass
class CollectionResult:
    quotes: list[StockQuote] = field(default_factory=list)
    requested: int = 0
    failed_codes: list[str] = field(default_factory=list)
    started_at: str = ""
    finished_at: str = ""
    @property
    def succeeded(self) -> int:
        return len(self.quotes)

class StockCollector:
    def __init__(self, client: QuoteClient, batch_size: int = 80):
        if batch_size < 1:
            raise ValueError("batch_size 必须大于 0")
        self.client = client
        self.batch_size = batch_size

    def collect(self, codes: list[str]) -> CollectionResult:
        result = CollectionResult(requested=len(codes),
            started_at=datetime.now().astimezone().isoformat(timespec="seconds"))
        for offset in range(0, len(codes), self.batch_size):
            batch = codes[offset:offset + self.batch_size]
            try:
                quotes = self.client.fetch_many(batch, batch_size=self.batch_size)
                result.quotes.extend(quotes)
                received = {quote.code for quote in quotes}
                result.failed_codes.extend(code for code in batch if code not in received)
            except Exception:
                result.failed_codes.extend(batch)
        result.finished_at = datetime.now().astimezone().isoformat(timespec="seconds")
        return result
