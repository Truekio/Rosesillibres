"""Backtest de la estrategia.

Ejemplos:
    python backtest.py --synthetic
    python backtest.py --start 2015-01-01
    python backtest.py --symbols SPY AAPL --start 2018-01-01
"""
import argparse

import numpy as np
import pandas as pd

import data
from config import FEE_PER_SIDE, SYMBOLS, Params
from strategy import add_indicators, position_fraction


def run_backtest(df: pd.DataFrame, p: Params, capital: float = 10_000, fee: float = FEE_PER_SIDE):
    """Las señales se calculan al cierre; la orden se ejecuta en la apertura siguiente."""
    d = add_indicators(df, p)
    frac = position_fraction(p)
    cash, shares, stop, entry_px = capital, 0, 0.0, 0.0
    pending = None
    equity, trades = [], []

    for ts, r in d.iterrows():
        if pending == "buy" and shares == 0:
            px = r.open * (1 + fee)
            qty = int(cash * frac / px)
            if qty > 0:
                cash -= qty * px
                shares, entry_px, stop = qty, px, px * (1 - p.stop_loss)
        elif pending == "sell" and shares > 0:
            px = r.open * (1 - fee)
            cash += shares * px
            trades.append(px / entry_px - 1)
            shares = 0
        pending = None

        # Stop-loss intradía (si hay hueco a la baja, se ejecuta a la apertura)
        if shares > 0 and r.low <= stop:
            px = min(stop, r.open) * (1 - fee)
            cash += shares * px
            trades.append(px / entry_px - 1)
            shares = 0

        if shares == 0 and r.entry:
            pending = "buy"
        elif shares > 0 and r.exit:
            pending = "sell"

        equity.append(cash + shares * r.close)

    eq = pd.Series(equity, index=d.index)
    return eq, trades, d


def metrics(eq: pd.Series, trades: list, bench: pd.Series) -> dict:
    rets = eq.pct_change().dropna()
    years = max((eq.index[-1] - eq.index[0]).days / 365.25, 1e-9)
    dd = (eq / eq.cummax() - 1).min()
    return {
        "Retorno total": f"{eq.iloc[-1] / eq.iloc[0] - 1:.1%}",
        "Retorno anual (CAGR)": f"{(eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1:.1%}",
        "Sharpe": f"{rets.mean() / rets.std() * np.sqrt(252):.2f}" if rets.std() > 0 else "n/a",
        "Máx. drawdown": f"{dd:.1%}",
        "Operaciones": len(trades),
        "% ganadoras": f"{np.mean([t > 0 for t in trades]):.0%}" if trades else "n/a",
        "Comprar y mantener": f"{bench.iloc[-1] / bench.iloc[0] - 1:.1%}",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", nargs="+", default=SYMBOLS)
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--end", default=None)
    ap.add_argument("--capital", type=float, default=10_000)
    ap.add_argument("--synthetic", action="store_true", help="datos falsos para probar el código")
    args = ap.parse_args()

    p = Params()
    curves, benches, all_trades = [], [], []
    for i, sym in enumerate(args.symbols):
        df = data.synthetic(seed=i) if args.synthetic else data.load_yahoo(sym, args.start, args.end)
        eq, trades, d = run_backtest(df, p, args.capital / len(args.symbols))
        curves.append(eq)
        benches.append(d["close"] / d["close"].iloc[0] * args.capital / len(args.symbols))
        all_trades += trades
        print(f"{sym}: {eq.iloc[-1] / eq.iloc[0] - 1:+.1%} ({len(trades)} operaciones)")

    total = pd.concat(curves, axis=1).ffill().bfill().sum(axis=1)
    bench = pd.concat(benches, axis=1).ffill().bfill().sum(axis=1)
    print("\n=== Cartera ===")
    for k, v in metrics(total, all_trades, bench).items():
        print(f"{k:24s}{v}")
    print("\nRecuerda: un buen backtest no garantiza resultados futuros.")


if __name__ == "__main__":
    main()
