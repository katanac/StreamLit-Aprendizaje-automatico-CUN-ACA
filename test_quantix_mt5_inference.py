
import MetaTrader5 as mt5
import pandas as pd
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from streamlit_integration import prepare_market_data, predict_market

SYMBOL = "XAUUSD"
TIMEFRAME = mt5.TIMEFRAME_M5
BARS = 2500

print("\nQUANTIX V1 - TEST DE INFERENCIA MT5")
print("=" * 55)

if not mt5.initialize():
    raise RuntimeError(f"No se pudo conectar con MT5: {mt5.last_error()}")

try:
    rates = mt5.copy_rates_from_pos(
        SYMBOL,
        TIMEFRAME,
        1,
        BARS
    )

    if rates is None or len(rates) == 0:
        raise RuntimeError(f"No llegaron velas: {mt5.last_error()}")

    candles = pd.DataFrame(rates)
    candles["time"] = pd.to_datetime(
        candles["time"],
        unit="s",
        utc=True
    )

    print(f"Velas recibidas: {len(candles)}")
    print(f"Primera vela: {candles['time'].min()}")
    print(f"Última vela: {candles['time'].max()}")

    print("\nPreparando datos con pipeline V1...")

    prepared = prepare_market_data(candles, time_basis="utc")

    print("\nPreparación completada.")
    print("Tipo de resultado:", type(prepared))
    print("Resultado de preparación:")
    print(prepared)

    print("\nTEST FINALIZADO: REVISAR RESULTADO")

finally:
    mt5.shutdown()
