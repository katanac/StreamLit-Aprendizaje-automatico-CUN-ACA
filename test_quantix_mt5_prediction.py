
import MetaTrader5 as mt5
import pandas as pd
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from streamlit_integration.prediction_service import (
    load_models,
    predict_from_candles,
    model_info
)

SYMBOL = "XAUUSD"
BARS = 2500

print("\nQUANTIX V1 - PRIMERA PREDICCION CON VANTAGE")
print("=" * 60)

# 1. Información del modelo de producción
print("\nCONFIGURACION DE PRODUCCION:")
info = model_info()
print(info)

# 2. Conexión MT5
if not mt5.initialize():
    raise RuntimeError(f"Error conectando MT5: {mt5.last_error()}")

try:
    # 3. Obtener velas cerradas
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

    print(f"\nVelas recibidas: {len(candles)}")
    print(f"Última vela: {candles['time'].iloc[-1]}")

    # 4. Cargar únicamente XGBoost
    print("\nCargando XGBoost y verificando SHA256...")
    models = load_models(names=["xgboost"])
    print("Modelo cargado correctamente.")

    # 5. Ejecutar pipeline e inferencia V1
    print("\nEjecutando inferencia...")
    result = predict_from_candles(
        candles,
        models=models,
        last=1,
        time_basis="utc"
    )

    # 6. Mostrar resultado
    print("\nRESULTADO DE PREDICCION:")
    print("Tipo:", type(result))
    print("Columnas:", list(result.columns))
    print(result.to_string(index=False))

    print("\nPREDICCION FINALIZADA")
    print("No se enviaron órdenes al mercado.")

finally:
    mt5.shutdown()
