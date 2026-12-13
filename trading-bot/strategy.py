"""Estrategia: tendencia (cruce de medias) + filtro RSI + stop-loss. Solo largos."""
import pandas as pd

from config import Params


def rsi(close: pd.Series, n: int) -> pd.Series:
    delta = close.diff()
    up = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    down = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / down.replace(0, 1e-12)
    return 100 - 100 / (1 + rs)


def add_indicators(df: pd.DataFrame, p: Params) -> pd.DataFrame:
    """Añade indicadores y las señales `entry` / `exit` (calculadas al cierre de cada vela)."""
    out = df.copy()
    out["sma_fast"] = out["close"].rolling(p.fast).mean()
    out["sma_slow"] = out["close"].rolling(p.slow).mean()
    out["rsi"] = rsi(out["close"], p.rsi_period)
    trend_up = out["sma_fast"] > out["sma_slow"]
    out["entry"] = trend_up & (out["rsi"] < p.rsi_max)
    out["exit"] = ~trend_up
    return out.dropna()


def position_fraction(p: Params) -> float:
    """Fracción del capital a invertir para que un stop-loss cueste `risk_per_trade`."""
    return min(p.max_position, p.risk_per_trade / p.stop_loss)
