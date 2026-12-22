"""Prediccion a partir de velas crudas."""
from __future__ import annotations
import pandas as pd
from streamlit_integration import load_models, predict_market, prepare_market_data
from src.configuration import load_production


def predict_from_candles(candles: pd.DataFrame, model=None, models=None, last=300, time_basis="server") -> pd.DataFrame:
    """Velas crudas -> probabilidades por vela (columnas en README, seccion Streamlit)."""
    return predict_market(prepare_market_data(candles, time_basis), model, models, last)


def model_info() -> dict:
    """Modelo seleccionado, barreras, umbrales y fechas de entrenamiento, para mostrar en pantalla."""
    p = load_production()
    return {k: p[k] for k in ("selected_model", "barriers", "policies", "split_dates", "created_utc")}


__all__ = ["load_models", "predict_from_candles", "model_info"]
