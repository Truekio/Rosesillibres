"""Bot de trading automático para Alpaca (acciones / ETFs).

Pensado para ejecutarse UNA vez al día, después del cierre del mercado (cron, GitHub Actions, etc.).
Las órdenes quedan en cola y se ejecutan en la apertura siguiente, igual que en el backtest.

    python bot.py --dry-run     # solo muestra lo que haría, sin enviar órdenes
    python bot.py               # paper trading (dinero ficticio) -> modo por defecto
    python bot.py --live        # DINERO REAL: pide confirmación explícita

Variables de entorno: ALPACA_KEY, ALPACA_SECRET (ver .env.example).
Kill switch: si existe un archivo llamado STOP en esta carpeta, el bot no opera.
"""
import argparse
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from config import MAX_OPEN_POSITIONS, SYMBOLS, Params
from strategy import add_indicators, position_fraction

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("bot.log")],
)
log = logging.getLogger("bot")


def get_bars(data_client, symbol: str, market_open: bool, p: Params) -> pd.DataFrame:
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame

    req = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame.Day,
        start=datetime.now(timezone.utc) - timedelta(days=(p.slow + 30) * 2),
        feed="iex",  # feed gratuito; cambia a "sip" si tienes suscripción
    )
    df = data_client.get_stock_bars(req).df
    if isinstance(df.index, pd.MultiIndex):
        df = df.droplevel(0)
    df.index = pd.to_datetime(df.index).tz_localize(None)
    if market_open:  # la última vela aún no está completa
        df = df.iloc[:-1]
    return df[["open", "high", "low", "close", "volume"]]


def cancel_open_orders(trading, symbol: str):
    from alpaca.trading.enums import QueryOrderStatus
    from alpaca.trading.requests import GetOrdersRequest

    for o in trading.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=[symbol])):
        trading.cancel_order_by_id(o.id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()

    if Path("STOP").exists():
        log.warning("Archivo STOP encontrado: el bot no opera.")
        return

    key, secret = os.getenv("ALPACA_KEY"), os.getenv("ALPACA_SECRET")
    if not key or not secret:
        raise SystemExit("Faltan ALPACA_KEY / ALPACA_SECRET (ver .env.example).")

    if args.live:
        if input("MODO REAL con dinero de verdad. Escribe 'SI OPERAR' para continuar: ") != "SI OPERAR":
            raise SystemExit("Cancelado.")

    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.trading.client import TradingClient
    from alpaca.trading.enums import OrderClass, OrderSide, TimeInForce
    from alpaca.trading.requests import MarketOrderRequest, StopLossRequest

    trading = TradingClient(key, secret, paper=not args.live)
    data_client = StockHistoricalDataClient(key, secret)
    p = Params()

    account = trading.get_account()
    equity = float(account.equity)
    clock = trading.get_clock()
    positions = {pos.symbol: pos for pos in trading.get_all_positions()}
    log.info("Modo=%s equity=%.2f posiciones=%s", "REAL" if args.live else "PAPER", equity, list(positions))

    for sym in SYMBOLS:
        try:
            d = add_indicators(get_bars(data_client, sym, clock.is_open, p), p)
            last = d.iloc[-1]
            held = sym in positions

            if not held and last.entry and len(positions) < MAX_OPEN_POSITIONS:
                px = float(last.close)
                qty = int(equity * position_fraction(p) / px)
                if qty < 1:
                    log.info("%s: señal de compra pero capital insuficiente", sym)
                    continue
                log.info("%s: COMPRAR %d (~%.2f), stop %.2f", sym, qty, px, px * (1 - p.stop_loss))
                if not args.dry_run:
                    trading.submit_order(
                        MarketOrderRequest(
                            symbol=sym, qty=qty, side=OrderSide.BUY,
                            time_in_force=TimeInForce.DAY,
                            order_class=OrderClass.OTO,
                            stop_loss=StopLossRequest(stop_price=round(px * (1 - p.stop_loss), 2)),
                        )
                    )
                    positions[sym] = None  # cuenta para el límite de posiciones
            elif held and last.exit:
                log.info("%s: VENDER (tendencia rota)", sym)
                if not args.dry_run:
                    cancel_open_orders(trading, sym)
                    trading.close_position(sym)
            else:
                log.info("%s: sin cambios (held=%s, rsi=%.0f)", sym, held, last.rsi)
        except Exception:
            log.exception("%s: error, se salta este símbolo", sym)


if __name__ == "__main__":
    main()
