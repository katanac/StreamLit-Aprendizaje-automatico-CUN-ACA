"""Senales y paper trading."""
from __future__ import annotations
import pandas as pd
from streamlit_integration import (evaluate_completed_signals, generate_signal, get_signal_history,
                                   prepare_market_data)


def signal_from_candles(candles: pd.DataFrame, model=None, models=None, record=True, exposure_oz=1.0,
                        time_basis="server", now=None) -> dict:
    """Primero resuelve senales anteriores con las velas nuevas y despues predice la ultima vela cerrada.

    now: hora actual en la misma base que las velas; descarta la vela en formacion."""
    m = prepare_market_data(candles, time_basis, drop_unclosed_after=now)
    summary = evaluate_completed_signals(m) if record else None
    s = generate_signal(m, model, models, exposure_oz, record=record)
    return {"signal": s, "paper_trading": summary}


__all__ = ["signal_from_candles", "get_signal_history"]
