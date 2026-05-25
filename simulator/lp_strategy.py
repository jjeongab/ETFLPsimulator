import numpy as np
from dataclasses import dataclass
from .orderbook import Quote


@dataclass
class LPStrategy:
    base_spread_pct: float = 0.04    # 4 bps
    max_inventory: float = 10_000    # max net position in KRW
    vol_multiplier: float = 2.0      # widen spread when vol is high
    inventory_skew: float = 0.5      # skew aggressiveness

    def compute_quote(
        self,
        mid: float,
        realized_vol: float,
        inventory: float,
        lot_size: float = 1000,
    ) -> Quote:
        vol_adj = 1 + self.vol_multiplier * realized_vol
        half_spread = mid * (self.base_spread_pct / 2) * vol_adj

        # Skew quotes to reduce inventory risk
        inv_ratio = np.clip(inventory / self.max_inventory, -1, 1)
        skew = mid * self.base_spread_pct * self.inventory_skew * inv_ratio

        bid = round(mid - half_spread - skew, 4)
        ask = round(mid + half_spread - skew, 4)
        return Quote(bid=bid, ask=ask, size=lot_size)

    def should_trade(
        self,
        quote: Quote,
        market_price: float,
        arrival_prob: float = 0.15,
    ) -> str | None:
        """
        Simulate market order arrivals. With prob=arrival_prob a market order
        arrives; it buys from us (we sell) or sells to us (we buy) with equal prob.
        Orders only execute if our quote is inside the market mid ± noise.
        """
        if np.random.random() > arrival_prob:
            return None
        noise = market_price * 0.0002 * np.random.randn()
        effective_price = market_price + noise
        if effective_price >= quote.ask:
            return "sell"   # market order buys from us
        if effective_price <= quote.bid:
            return "buy"    # market order sells to us
        return None
