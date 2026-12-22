"""Guardado y carga de modelos. Verifica SHA256 antes de deserializar."""
from __future__ import annotations
import warnings
from pathlib import Path
import joblib
import numpy as np
import sklearn
import xgboost as xgb
from src.configuration import MODELS_DIR, load_production
from src.data.loader import sha256_file

MODEL_NAMES = {"random_forest": "Random Forest", "xgboost": "XGBoost", "mlp": "MLP"}


class LoadedModel:
    """Modelo + calibrador con el orden de variables fijado en el entrenamiento."""

    def __init__(self, key, model, calibrator, features, policy):
        self.key, self.name = key, MODEL_NAMES[key]
        self.model, self.calibrator, self.features, self.policy = model, calibrator, features, policy

    def predict_proba(self, feats) -> np.ndarray:
        """Probabilidades calibradas, columnas HOLD, BUY, SELL."""
        miss = [c for c in self.features if c not in feats.columns]
        if miss:
            raise ValueError(f"Faltan variables: {miss}")
        X = feats[self.features].to_numpy("float32")
        if not np.isfinite(X).all():
            raise ValueError("Las variables contienen nulos: faltan velas previas.")
        return self.calibrator.transform(np.asarray(self.model.predict_proba(X), dtype=float))


def save_model(key: str, model, calibrator) -> dict:
    d = MODELS_DIR / key; d.mkdir(parents=True, exist_ok=True)
    f = d / ("model.json" if key == "xgboost" else "model.joblib")
    model.save_model(f) if key == "xgboost" else joblib.dump(model, f, compress=3)
    joblib.dump(calibrator, d / "calibrator.joblib", compress=3)
    return {p.relative_to(MODELS_DIR).as_posix(): sha256_file(p) for p in (f, d / "calibrator.joblib")}


def load_models(names: list[str] | None = None) -> dict[str, LoadedModel]:
    """Carga los modelos exportados. En Streamlit: envolver con st.cache_resource."""
    prod = load_production()
    if prod["versions"]["scikit-learn"] != sklearn.__version__:
        warnings.warn(f"Modelos creados con scikit-learn {prod['versions']['scikit-learn']}; "
                      f"instalado {sklearn.__version__}. Use requirements.txt.")
    for rel, h in prod["artifacts"].items():
        p = Path(MODELS_DIR / rel)
        if not p.exists():
            raise FileNotFoundError(f"Falta el artefacto {p}")
        if sha256_file(p) != h:
            raise RuntimeError(f"El artefacto {rel} no coincide con su SHA256; no se carga.")
    out = {}
    for k in names or list(MODEL_NAMES):
        if k not in MODEL_NAMES:
            raise KeyError(f"Modelo desconocido: {k}. Opciones: {list(MODEL_NAMES)}")
        if k == "xgboost":
            m = xgb.XGBClassifier(); m.load_model(MODELS_DIR / k / "model.json")
        else:
            m = joblib.load(MODELS_DIR / k / "model.joblib")
        if hasattr(m, "n_jobs"):
            m.n_jobs = 1
        out[k] = LoadedModel(k, m, joblib.load(MODELS_DIR / k / "calibrator.joblib"),
                             prod["features"], prod["policies"][k])
    return out
