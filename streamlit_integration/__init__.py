"""Punto de entrada para el equipo Streamlit: from streamlit_integration import generate_signal, ..."""
import sys
from pathlib import Path
_root = str(Path(__file__).resolve().parents[1])
if _root not in sys.path:
    sys.path.insert(0, _root)
from src.preprocessing.cleaning import MarketDataError, prepare_market_data  # noqa: E402
from src.features.feature_engineering import calculate_features  # noqa: E402
from src.models.model_loader import load_models  # noqa: E402
from src.inference.prediction_engine import predict_market  # noqa: E402
from src.signal_engine.signal_engine import (evaluate_completed_signals, generate_signal,  # noqa: E402
                                             get_signal_history)
from src.risk_engine.risk_engine import calculate_potential_profit, calculate_risk  # noqa: E402
from src.models.model_metrics import get_model_metrics  # noqa: E402
__all__ = ["MarketDataError", "prepare_market_data", "calculate_features", "load_models", "predict_market",
           "generate_signal", "get_signal_history", "evaluate_completed_signals", "calculate_risk",
           "calculate_potential_profit", "get_model_metrics"]
