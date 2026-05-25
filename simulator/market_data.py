import numpy as np
import pandas as pd
import yfinance as yf


def fetch_price_series(ticker: str, period: str = "6mo") -> pd.DataFrame:
    df = yf.download(ticker, period=period, auto_adjust=True, progress=False)
    df = df[["Close", "Volume"]].dropna()
    df.columns = ["close", "volume"]
    df["returns"] = df["close"].pct_change()
    df["realized_vol"] = df["returns"].rolling(20).std() * np.sqrt(252)
    return df.dropna()


def generate_intraday_path(
    S0: float, daily_vol: float, n_ticks: int = 390
) -> np.ndarray:
    """Simulate intraday price path (390 = 1-min bars in a US session)."""
    dt = 1 / (252 * 390)
    sigma_tick = daily_vol * np.sqrt(dt * 252)
    shocks = np.random.normal(0, sigma_tick, n_ticks)
    path = S0 * np.exp(np.cumsum(shocks))
    return path
