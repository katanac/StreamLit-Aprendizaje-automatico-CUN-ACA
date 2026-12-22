"""Politica de decision vectorizada: la MISMA en backtest e inferencia."""
from __future__ import annotations
import numpy as np
from src.validation.simulator import tradable_mask


def expected_r(p, win_r, fail_r):
    return p * win_r - (1 - p) * fail_r


def decide(P, ind, policy: dict, horizon: int):
    """Devuelve (senal {-1,0,1}, probabilidad del lado elegido, lado evaluado, filtros)."""
    side = np.where(P[:, 1] >= P[:, 2], 1, -1)
    p = np.maximum(P[:, 1], P[:, 2])
    filt = {"probability": p >= policy["threshold"],
            "expectancy": expected_r(p, policy["win_R"], policy["fail_R"]) > 0,
            "schedule": tradable_mask(ind, horizon),
            "spread": (ind.spread_usd / ind.atr14).to_numpy() <= policy["max_spread_atr"]}
    ok = np.logical_and.reduce(list(filt.values()))
    return np.where(ok, side, 0), p, side, filt
