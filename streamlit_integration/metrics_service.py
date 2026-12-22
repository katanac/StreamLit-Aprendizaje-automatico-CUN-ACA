"""Metricas y tablas ya calculadas por el notebook (fuera de muestra)."""
from __future__ import annotations
import pandas as pd
from src.configuration import ROOT
from streamlit_integration import get_model_metrics


def comparison_table() -> pd.DataFrame:
    """Una fila por modelo: clasificacion y resultado financiero en el conjunto de prueba."""
    d = get_model_metrics()["models"]
    return pd.DataFrame({k: {"model": v["name"], **{f"cls_{a}": b for a, b in v["test"].items() if not isinstance(b, list)},
                             **{f"fin_{a}": b for a, b in v["test_trading"].items()}} for k, v in d.items()}).T


def equity_curve(model: str) -> pd.DataFrame:
    """Operaciones del backtest de prueba con R acumulado."""
    t = pd.read_csv(ROOT / "reports" / f"oos_trades_{model}.csv", parse_dates=["time"])
    t["equity_R"] = t.R.cumsum()
    return t


def calibration_curve(model: str) -> list[dict]:
    return get_model_metrics(model)["calibration_test"]


def strategy_table() -> pd.DataFrame:
    return pd.read_csv(ROOT / "reports" / "strategy_comparison.csv")
