import sys
from pathlib import Path
import pandas as pd
import pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def candles():
    return pd.read_csv(ROOT / "data" / "processed" / "demo_candles_m5.csv")


@pytest.fixture(scope="session")
def market(candles):
    from streamlit_integration import prepare_market_data
    return prepare_market_data(candles)


@pytest.fixture(scope="session")
def models():
    from streamlit_integration import load_models
    return load_models()
