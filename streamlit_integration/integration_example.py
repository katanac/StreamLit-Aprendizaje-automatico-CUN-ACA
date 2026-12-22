"""Ejemplo ejecutable:  python streamlit_integration/integration_example.py [--csv velas.csv] [--model xgboost]

Sin --csv usa data/processed/demo_candles_m5.csv: velas reales del tramo de prueba, que los
modelos no vieron al entrenar. El resultado es el que calcule el modelo, incluido HOLD."""
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd  # noqa: E402
from streamlit_integration import (generate_signal, get_model_metrics, load_models, predict_market,  # noqa: E402
                                   prepare_market_data)
from streamlit_integration.chart_data_service import chart_data  # noqa: E402


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--csv", default=str(ROOT / "data" / "processed" / "demo_candles_m5.csv"))
    a.add_argument("--model", choices=["random_forest", "xgboost", "mlp"])
    a.add_argument("--time-basis", default="server", choices=["server", "utc"])
    a = a.parse_args()
    models = load_models()
    print("Modelos cargados:", ", ".join(m.name for m in models.values()))
    raw = pd.read_csv(a.csv)
    m = prepare_market_data(raw, a.time_basis)
    print(f"Velas: {len(m)}  ({m.time.iloc[0]} -> {m.time.iloc[-1]}, hora de servidor)\n")
    print("Ultimas probabilidades:")
    print(predict_market(m, a.model, models, last=5).drop(columns="time_utc").to_string(index=False, float_format="%.3f"))
    s = generate_signal(m, a.model, models)
    print("\nRespuesta estructurada:\n" + json.dumps(s, indent=2, ensure_ascii=False))
    c = chart_data(raw, 100, s, a.time_basis)
    print(f"\nGrafico: {len(c['candles']['time'])} velas, {len(c['structure'])} eventos de estructura")
    key = a.model or next(k for k, v in models.items() if v.name == s["model"])
    t = get_model_metrics(key)["test_trading"]
    print("Resultado fuera de muestra del modelo:", {k: t.get(k) for k in ("trades", "win_rate", "profit_factor", "expectancy_R")})


if __name__ == "__main__":
    main()
