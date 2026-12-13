"""Carga de datos históricos diarios (OHLCV)."""
import numpy as np
import pandas as pd


def load_yahoo(symbol: str, start: str, end: str | None = None) -> pd.DataFrame:
    import yfinance as yf

    df = yf.download(symbol, start=start, end=end, auto_adjust=True, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns = [c.lower() for c in df.columns]
    return df[["open", "high", "low", "close", "volume"]].dropna()


def load_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.columns = [c.lower() for c in df.columns]
    return df[["open", "high", "low", "close", "volume"]].dropna()


def synthetic(seed: int = 0, days: int = 1500) -> pd.DataFrame:
    """Datos sintéticos con regímenes alcistas/bajistas, solo para probar el código."""
    rng = np.random.default_rng(seed)
    drift = np.repeat(rng.choice([0.0006, -0.0004, 0.0002], size=days // 100 + 1), 100)[:days]
    ret = drift + rng.normal(0, 0.011, days)
    close = 100 * np.exp(np.cumsum(ret))
    open_ = np.r_[close[0], close[:-1]] * (1 + rng.normal(0, 0.002, days))
    spread = np.abs(rng.normal(0, 0.006, days))
    high = np.maximum(open_, close) * (1 + spread)
    low = np.minimum(open_, close) * (1 - spread)
    idx = pd.bdate_range("2018-01-01", periods=days)
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": 1e6}, index=idx
    )
