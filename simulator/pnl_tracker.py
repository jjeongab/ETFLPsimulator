from dataclasses import dataclass, field
from typing import List
import pandas as pd


@dataclass
class Trade:
    tick: int
    side: str        # "buy" or "sell"
    price: float
    size: float
    mid: float


@dataclass
class PnLTracker:
    trades: List[Trade] = field(default_factory=list)
    inventory: float = 0.0      # units held
    cash: float = 0.0           # realized cash flow

    def record(self, trade: Trade):
        self.trades.append(trade)
        if trade.side == "buy":
            self.inventory += trade.size
            self.cash -= trade.price * trade.size
        else:
            self.inventory -= trade.size
            self.cash += trade.price * trade.size

    def mark_to_market(self, current_price: float) -> float:
        return self.cash + self.inventory * current_price

    def realized_pnl(self) -> float:
        return self.cash

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame([
            {
                "tick": t.tick,
                "side": t.side,
                "price": t.price,
                "size": t.size,
                "mid": t.mid,
                "spread_captured": abs(t.price - t.mid),
            }
            for t in self.trades
        ])
