"""Metricas de clasificacion probabilistica y lectura de las metricas exportadas."""
from __future__ import annotations
import json
import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score, confusion_matrix, f1_score, log_loss,
                             precision_score, recall_score, roc_auc_score)
from src.configuration import ROOT


def classification_metrics(y, P) -> dict:
    """y en {0,1,2}; P con columnas HOLD, BUY, SELL. Las clases se eligen por argmax."""
    y, P = np.asarray(y), np.asarray(P)
    h = P.argmax(1); Y = np.eye(3)[y]; prior = Y.mean(0)
    ll, base = log_loss(y, P, labels=[0, 1, 2]), -(prior * np.log(prior)).sum()
    s = y > 0                                        # direccion: BUY frente a SELL
    out = {"accuracy": accuracy_score(y, h), "accuracy_majority": prior.max(),
           "precision_macro": precision_score(y, h, average="macro", zero_division=0),
           "recall_macro": recall_score(y, h, average="macro", zero_division=0),
           "f1_macro": f1_score(y, h, average="macro", zero_division=0),
           "roc_auc_ovr": roc_auc_score(y, P, multi_class="ovr", labels=[0, 1, 2]),
           "auc_direction": roc_auc_score(y[s] == 1, P[s, 1] / (P[s, 1] + P[s, 2])),
           "brier": ((P - Y) ** 2).sum(1).mean(), "brier_base": (prior * (1 - prior)).sum(),
           "log_loss": ll, "log_loss_base": base, "skill_pct": 100 * (1 - ll / base)}
    for k, n in ((1, "buy"), (2, "sell")):
        out[f"precision_{n}"] = precision_score(y == k, h == k, zero_division=0)
        out[f"recall_{n}"] = recall_score(y == k, h == k, zero_division=0)
        out[f"f1_{n}"] = f1_score(y == k, h == k, zero_division=0)
        out[f"roc_auc_{n}"] = roc_auc_score(y == k, P[:, k])
        out[f"pr_auc_{n}"] = average_precision_score(y == k, P[:, k])
        out[f"prevalence_{n}"] = prior[k]
    out["confusion_matrix"] = confusion_matrix(y, h, labels=[0, 1, 2]).tolist()
    return {k: (float(v) if np.isscalar(v) else v) for k, v in out.items()}


def get_model_metrics(model: str | None = None) -> dict:
    """Metricas guardadas por el notebook (reports/metrics.json)."""
    d = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))
    if model is None:
        return d
    if model not in d["models"]:
        raise KeyError(f"Modelo desconocido: {model}. Opciones: {list(d['models'])}")
    return d["models"][model]
