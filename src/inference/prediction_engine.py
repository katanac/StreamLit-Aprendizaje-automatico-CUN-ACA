"""Motor de prediccion independiente del notebook."""
from __future__ import annotations
import pandas as pd
from src.configuration import load_config, load_production
from src.features.feature_engineering import calculate_features, compute_indicators, regimes
from src.models.model_loader import load_models
from src.preprocessing.cleaning import MarketDataError

_CACHE: dict = {}


def cached_models():
    if not _CACHE:
        _CACHE.update(load_models())
    return _CACHE


def _resolve(model):
    prod = load_production()
    key = model or prod["selected_model"]
    if key not in prod["policies"]:
        raise KeyError(f"Modelo desconocido: {key}. Opciones: {list(prod['policies'])}")
    return key, prod


def predict_market(market: pd.DataFrame, model: str | None = None, models: dict | None = None,
                   last: int | None = None) -> pd.DataFrame:
    """Probabilidades calibradas por vela cerrada.

    market : salida de prepare_market_data (minimo 1500 velas).
    model  : 'random_forest' | 'xgboost' | 'mlp' | None (el seleccionado).
    last   : devolver solo las ultimas N velas.
    Salida : time, time_utc, close, prob_hold, prob_buy, prob_sell, trend_regime, vol_regime, model.
    """
    need = load_config()["features"]["min_bars"]
    if "spread_usd" not in market.columns:
        raise MarketDataError("Pase primero las velas por prepare_market_data().")
    if len(market) < need:
        raise MarketDataError(f"Se necesitan al menos {need} velas M5; se recibieron {len(market)}.")
    key, _ = _resolve(model)
    lm = (models or cached_models())[key]
    ind = compute_indicators(market)
    f, r = calculate_features(market, ind), regimes(ind)
    sl = slice(max(need - 1, len(market) - (last or len(market))), None)
    P = lm.predict_proba(f.iloc[sl])
    out = market.iloc[sl][["time", "time_utc", "close"]].copy()
    out["prob_hold"], out["prob_buy"], out["prob_sell"] = P.T
    out["trend_regime"], out["vol_regime"] = r.trend_regime.iloc[sl], r.vol_regime.iloc[sl]
    out["model"] = lm.name
    return out.reset_index(drop=True)
