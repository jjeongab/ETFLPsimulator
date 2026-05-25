from dataclasses import dataclass, field
from typing import List


@dataclass
class Quote:
    bid: float
    ask: float
    size: float

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2

    @property
    def spread(self) -> float:
        return self.ask - self.bid


@dataclass
class OrderBook:
    mid_price: float
    levels: int = 5
    base_spread: float = 0.02   # % of mid
    level_gap: float = 0.005    # % per level

    def get_quotes(self) -> List[Quote]:
        quotes = []
        for i in range(1, self.levels + 1):
            half = self.mid_price * (self.base_spread / 2 + self.level_gap * (i - 1))
            quotes.append(Quote(
                bid=round(self.mid_price - half, 4),
                ask=round(self.mid_price + half, 4),
                size=round(1000 / i, 0),
            ))
        return quotes

    def best_bid(self) -> float:
        return self.get_quotes()[0].bid

    def best_ask(self) -> float:
        return self.get_quotes()[0].ask
