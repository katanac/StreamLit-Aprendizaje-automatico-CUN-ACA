"""Datos listos para graficar (listas y tipos nativos; sirven para Plotly o lightweight-charts)."""
from __future__ import annotations
import numpy as np
import pandas as pd
from src.features.feature_engineering import compute_indicators
from streamlit_integration import get_signal_history, prepare_market_data


def chart_data(candles: pd.DataFrame, bars: int = 300, signal: dict | None = None,
               time_basis: str = "server", history_path=None) -> dict:
    """candles, indicators, structure (eventos), levels (de `signal`) y markers (historial)."""
    x = compute_indicators(prepare_market_data(candles, time_basis)).tail(bars)
    iso = [t.isoformat() for t in x.time_utc]
    lst = lambda c: [None if not np.isfinite(v) else round(float(v), 3) for v in x[c]]
    ev = [{"time": iso[i], "type": n.upper(), "direction": "UP" if v > 0 else "DOWN", "price": round(float(x.close.iloc[i]), 2)}
          for n in ("bos", "choch", "sweep") for i, v in enumerate(x[n]) if v != 0]
    lev = {k: signal.get(k) for k in ("signal", "status", "entry", "stop_loss", "take_profit")} if signal else None
    h = get_signal_history(path=history_path)
    mk = []
    if len(h):
        h = h[(h.signal != "HOLD") & (pd.to_datetime(h.server_time) >= x.time.iloc[0])]
        cols = ["timestamp", "signal", "entry", "stop_loss", "take_profit", "status", "outcome"]
        mk = h[cols].astype(object).where(h[cols].notna(), None).to_dict("records")
    return {"candles": {"time": iso, **{c: lst(c) for c in ("open", "high", "low", "close")}},
            "indicators": {c: lst(c) for c in ("ema21", "ema50", "ema200", "bb_up", "bb_lo", "rsi14", "macd",
                                               "macd_signal", "macd_hist", "atr14", "swing_high", "swing_low")},
            "sessions": x.session.tolist(), "structure": ev, "levels": lev, "markers": mk}
