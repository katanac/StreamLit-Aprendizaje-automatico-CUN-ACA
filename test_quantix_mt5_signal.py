
import MetaTrader5 as mt5
import pandas as pd
import sys
from pathlib import Path
from pprint import pprint

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from streamlit_integration.prediction_service import load_models
from streamlit_integration.signal_service import signal_from_candles

SYMBOL = "XAUUSD"
BARS = 2500

print("\nQUANTIX V1 - TEST DEL MOTOR DE SEÑALES")
print("=" * 60)

if not mt5.initialize():
    raise RuntimeError(f"Error MT5: {mt5.last_error()}")

try:
    rates = mt5.copy_rates_from_pos(
        SYMBOL,
        mt5.TIMEFRAME_M5,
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
    print(f"Última vela UTC: {candles['time'].iloc[-1]}")

    print("\nCargando XGBoost...")
    models = load_models(names=["xgboost"])

    print("Ejecutando motor de señales...")
    result = signal_from_candles(
        candles,
        model="xgboost",
        models=models,
        record=False,
        time_basis="utc"
    )

    print("\nSEÑAL GENERADA:")
    pprint(result["signal"])

    print("\nPAPER TRADING:")
    pprint(result["paper_trading"])

    print("\nTEST FINALIZADO")
    print("Registro persistente: DESACTIVADO")
    print("Órdenes reales: NINGUNA")

finally:
    mt5.shutdown()
