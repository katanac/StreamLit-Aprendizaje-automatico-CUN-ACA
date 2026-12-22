"""Validacion y preparacion de velas M5 (la misma para entrenamiento e inferencia)."""
from __future__ import annotations
import numpy as np
import pandas as pd
from src.configuration import load_config

REQUIRED = ["open", "high", "low", "close"]
OPTIONAL = {"tick_volume": np.nan, "spread": np.nan}
TIME_ALIASES = ["time", "timestamp", "time_utc", "datetime"]


class MarketDataError(ValueError):
    """Las velas recibidas no cumplen el contrato de entrada."""


def _server_time(s: pd.Series, time_basis: str, offset_h: int) -> pd.Series:
    if pd.api.types.is_numeric_dtype(s):
        t = pd.to_datetime(s, unit="s", utc=True, errors="coerce")
    else:
        t = pd.to_datetime(s, utc=True, errors="coerce")
    if t.isna().any():
        raise MarketDataError(f"{int(t.isna().sum())} marcas de tiempo no se pueden interpretar.")
    if time_basis == "server":       # el rotulo +00:00 de MT5 es hora de servidor
        return t.dt.tz_localize(None)
    if time_basis == "utc":          # UTC verdadero -> servidor
        return t.dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=offset_h)
    raise MarketDataError("time_basis debe ser 'server' o 'utc'.")


def prepare_market_data(df: pd.DataFrame, time_basis: str = "server",
                        drop_unclosed_after=None) -> pd.DataFrame:
    """Valida y normaliza velas M5.

    Entrada : DataFrame con hora (time|timestamp|time_utc|datetime) y open, high, low, close.
              Opcionales: tick_volume, spread (en puntos).
    time_basis : 'server' = hora MT5 de Vantage (por defecto); 'utc' = UTC verdadero.
    drop_unclosed_after : hora actual, en la misma base; descarta la vela aun abierta.
    Salida  : DataFrame ordenado con 'time' (servidor), 'time_utc' (UTC real), 'time_ny',
              OHLC, tick_volume, spread y spread_usd.
    Errores : MarketDataError.
    """
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise MarketDataError("Se esperaba un DataFrame con velas.")
    cfg = load_config()
    off, point = cfg["data"]["server_minus_newyork_hours"], cfg["instrument"]["point"]
    d = df.copy()
    d.columns = [str(c).strip().lower() for c in d.columns]
    tc = next((c for c in TIME_ALIASES if c in d.columns), None)
    missing = [c for c in REQUIRED if c not in d.columns] + ([] if tc else ["time"])
    if missing:
        raise MarketDataError(f"Faltan columnas requeridas: {missing}")
    out = pd.DataFrame({"time": _server_time(d[tc], time_basis, off)})
    for c in REQUIRED:
        out[c] = pd.to_numeric(d[c], errors="coerce").astype(float)
    for c, v in OPTIONAL.items():
        out[c] = pd.to_numeric(d[c], errors="coerce").astype(float) if c in d else v
    if out[REQUIRED].isna().any().any() or not np.isfinite(out[REQUIRED].to_numpy()).all():
        raise MarketDataError("Hay precios nulos o no numericos.")
    if (out[REQUIRED] <= 0).any().any():
        raise MarketDataError("Hay precios menores o iguales a cero.")
    bad = (out.high < out[["open", "close", "low"]].max(axis=1)) | (out.low > out[["open", "close"]].min(axis=1))
    if bad.any():
        raise MarketDataError(f"{int(bad.sum())} velas con OHLC inconsistente.")
    out = out.sort_values("time", kind="stable").drop_duplicates("time", keep="last")
    if ((out.time.dt.minute % 5 != 0) | (out.time.dt.second != 0)).any():
        raise MarketDataError("Hay velas que no estan alineadas a 5 minutos.")
    if drop_unclosed_after is not None:
        now = _server_time(pd.Series([drop_unclosed_after]), time_basis, off).iloc[0]
        out = out[out.time + pd.Timedelta(minutes=5) <= now]
    out = out.reset_index(drop=True)
    ny = out.time - pd.Timedelta(hours=off)
    out["time_ny"] = ny
    out["time_utc"] = (ny.dt.tz_localize("America/New_York", ambiguous=np.ones(len(ny), bool),
                                         nonexistent="shift_forward").dt.tz_convert("UTC"))
    # Spread 0 o ausente = dato faltante: mediana causal de las ultimas 288 velas validas.
    s = out.spread.where(out.spread > 0)
    fill = s.rolling(288, min_periods=1).median().ffill()
    out["spread_imputed"] = s.isna()
    s = s.fillna(fill)
    if s.isna().any():
        s = s.fillna(18.0)           # mediana historica 2020-2026 (seccion 4 del notebook)
    out["spread"] = s
    out["spread_usd"] = s * point
    return out
