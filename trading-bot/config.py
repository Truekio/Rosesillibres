"""Configuración central del bot. Edita aquí símbolos y parámetros."""
from dataclasses import dataclass, field


@dataclass
class Params:
    # Tendencia: media rápida cruza por encima de la lenta -> comprar
    fast: int = 20
    slow: int = 50
    # Filtro: no comprar si el RSI está sobrecomprado
    rsi_period: int = 14
    rsi_max: float = 70.0
    # Gestión de riesgo
    stop_loss: float = 0.05        # 5% por debajo del precio de entrada
    risk_per_trade: float = 0.01   # arriesgar 1% del capital por operación
    max_position: float = 0.25     # máximo 25% del capital en un solo valor


SYMBOLS = ["SPY", "QQQ", "IWM", "XLF"]   # ETFs líquidos de ejemplo
MAX_OPEN_POSITIONS = 4
FEE_PER_SIDE = 0.0005                    # comisión + deslizamiento (0.05%)
