"""Riesgo y utilidad potencial. Sin `exposure_oz`, todo se expresa por 1 onza de exposicion."""
from __future__ import annotations
import math
from src.configuration import load_config

DISCLAIMER = ("Valores hipotéticos: el beneficio no está garantizado y el precio real de ejecución "
              "puede diferir del precio de referencia.")


def _num(**kw):
    for k, v in kw.items():
        if v is None or not math.isfinite(float(v)):
            raise ValueError(f"{k} debe ser un numero finito.")


def calculate_risk(side: str, entry: float, stop_loss: float, take_profit: float,
                   spread_usd: float, exposure_oz: float = 1.0) -> dict:
    """Riesgo y beneficio por operacion, brutos y netos.

    El spread ya esta dentro de `entry` en BUY (se compra a ASK) y dentro de la salida en SELL
    (los niveles se comparan con ASK); se informa, pero no se descuenta dos veces.
    Slippage: una ejecucion a mercado al entrar y otra al salir por SL. El TP es orden limitada."""
    _num(entry=entry, stop_loss=stop_loss, take_profit=take_profit, spread_usd=spread_usd, exposure_oz=exposure_oz)
    s = {"BUY": 1, "SELL": -1}.get(side)
    if s is None:
        raise ValueError("side debe ser BUY o SELL.")
    if s * (entry - stop_loss) <= 0 or s * (take_profit - entry) <= 0:
        raise ValueError("SL y TP no son coherentes con la direccion de la operacion.")
    if exposure_oz <= 0 or spread_usd < 0:
        raise ValueError("exposure_oz debe ser positivo y spread_usd no negativo.")
    c = load_config()["costs"]
    slip, comm = c["slippage_spread_fraction"] * spread_usd, c["commission_usd_per_oz"]
    risk, reward = abs(entry - stop_loss), abs(take_profit - entry)
    loss_n, win_n = risk + 2 * slip + comm, reward - slip - comm
    q = exposure_oz
    return {"exposure_oz": q, "unit": "USD por onza" if q == 1 else f"USD por {q:g} oz",
            "sl_distance": risk, "tp_distance": reward, "risk_reward": reward / risk,
            "gross_risk": risk * q, "gross_reward": reward * q,
            "net_loss_if_sl": loss_n * q, "net_gain_if_tp": win_n * q,
            "risk_reward_net": win_n / loss_n,
            "costs": {"spread": spread_usd * q, "slippage_round_trip": 2 * slip * q, "commission": comm * q},
            "disclaimer": DISCLAIMER}


def calculate_potential_profit(probability: float, risk: dict, avg_loss_fraction: float = 1.0) -> dict:
    """Expectancy = p x ganancia neta - (1 - p) x perdida neta.

    `avg_loss_fraction`: perdida media historica cuando NO se alcanza el TP, como fraccion del SL
    (incluye salidas por tiempo). Con 1.0 se obtiene el peor caso: todo fracaso pierde el SL."""
    _num(probability=probability, avg_loss_fraction=avg_loss_fraction)
    if not 0 <= probability <= 1:
        raise ValueError("probability debe estar entre 0 y 1.")
    w, l = risk["net_gain_if_tp"], risk["net_loss_if_sl"]
    la = l * avg_loss_fraction
    return {"probability_success": probability, "probability_failure": 1 - probability,
            "potential_gain": w, "potential_loss": l, "average_loss_if_not_tp": la,
            "expectancy": probability * w - (1 - probability) * la,
            "expectancy_worst_case": probability * w - (1 - probability) * l,
            "breakeven_probability": la / (w + la), "unit": risk["unit"], "disclaimer": DISCLAIMER}
