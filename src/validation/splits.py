"""Particiones cronologicas con purga y embargo."""
from __future__ import annotations
import numpy as np


def chronological_split(n: int, train=0.70, val=0.15, gap: int = 0) -> dict[str, np.ndarray]:
    """gap = velas eliminadas al final de cada bloque (purga >= horizonte + embargo)."""
    a, b = int(n * train), int(n * (train + val))
    return {"train": np.arange(0, a - gap), "validation": np.arange(a, b - gap), "test": np.arange(b, n)}


def walk_forward(n: int, folds: int, min_train: float, gap: int):
    """Ventana expansiva: entrena en [0, corte - gap) y evalua en [corte, corte + bloque)."""
    start = int(n * min_train); block = (n - start) // folds
    for k in range(folds):
        c = start + k * block
        yield np.arange(0, c - gap), np.arange(c, n if k == folds - 1 else c + block)
