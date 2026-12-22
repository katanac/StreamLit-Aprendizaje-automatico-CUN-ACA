"""Generacion de senales sobre velas cerradas y registro de paper trading. NO envia ordenes."""
from __future__ import annotations
import os
from pathlib import Path
import numpy as np
import pandas as pd
from src.configuration import ROOT, load_config
from src.features.feature_engineering import compute_indicators, regimes
from src.inference.prediction_engine import _resolve, cached_models, predict_market
from src.risk_engine.risk_engine import calculate_potential_profit, calculate_risk
from src.signal_engine.policy import decide
from src.strategies.strategy_engine import identify_strategy
from src.validation.simulator import OUTCOME, _walk

HISTORY_FILE = ROOT / "logs" / "signal_history.csv"
SIDE = {1: "BUY", -1: "SELL", 0: "HOLD"}
COLS = ["signal_id", "timestamp", "server_time", "symbol", "timeframe", "signal", "status", "reference_price",
        "entry", "stop_loss", "take_profit", "probability", "model", "strategy", "atr", "sl_atr", "tp_atr",
        "horizon_bars", "outcome", "executed_entry", "exit_price", "pnl_usd_oz", "pnl_R", "duration_bars"]


def _r(v, n=2):
    return round(float(v), n)


def generate_signal(market: pd.DataFrame, model: str | None = None, models: dict | None = None,
                    exposure_oz: float = 1.0, record: bool = False, history_path=None) -> dict:
    """Evalua la ULTIMA vela cerrada de `market` y devuelve un dict serializable a JSON.

    status: CANDIDATE    supera los filtros y la politica demostro ventaja neta en validacion;
            EXPERIMENTAL supera los filtros, pero la politica NO demostro ventaja neta;
            NO_TRADE     abstencion (signal = HOLD, sin niveles)."""
    key, prod = _resolve(model)
    lm = (models or cached_models())[key]
    b, pol, cfg = prod["barriers"], prod["policies"][key], load_config()
    pred = predict_market(market, key, models, last=1).iloc[-1]
    ind = compute_indicators(market)
    last = ind.iloc[[-1]]; x = last.iloc[0]
    P = np.array([[pred.prob_hold, pred.prob_buy, pred.prob_sell]])
    sig, p, side, filt = decide(P, last, pol, b["horizon"])
    sig, p, side = int(sig[0]), float(p[0]), int(side[0])
    ts = x.time_utc + pd.Timedelta(minutes=5)          # instante en que la vela queda cerrada
    out = {"signal_id": f"{cfg['instrument']['symbol']}-M5-{x.time_utc:%Y%m%dT%H%MZ}-{key}",
           "symbol": cfg["instrument"]["symbol"], "timeframe": cfg["instrument"]["timeframe"],
           "timestamp": ts.isoformat(), "candle_open_utc": x.time_utc.isoformat(),
           "server_time": x.time.isoformat(), "signal": SIDE[sig], "status": "NO_TRADE",
           "reference_price": _r(x.close), "entry": None, "stop_loss": None, "take_profit": None,
           "sl_distance": None, "tp_distance": None, "risk_reward": None,
           "probability": None, "probability_failure": None,
           "probabilities": {"HOLD": _r(pred.prob_hold, 4), "BUY": _r(pred.prob_buy, 4), "SELL": _r(pred.prob_sell, 4)},
           "strategy": None, "active_strategies": [], "regime": pred.trend_regime,
           "volatility_regime": pred.vol_regime, "session": x.session, "model": lm.name,
           "edge_validated": bool(pol["edge_validated"]), "horizon_bars": b["horizon"], "risk": None,
           "potential": None, "filters": {k: bool(v[0]) for k, v in filt.items()}, "justification": ""}
    if sig == 0:
        txt = {"probability": f"probabilidad {p:.1%} inferior al umbral {pol['threshold']:.1%}",
               "expectancy": "expectativa estimada no positiva",
               "schedule": "la operación no cabe antes del cierre diario",
               "spread": "spread demasiado alto frente al ATR"}
        out["justification"] = "Abstención: " + "; ".join(txt[k] for k, v in out["filters"].items() if not v) + "."
        if record:
            record_signal(out, x.atr14, b, history_path)
        return out
    entry = x.close + (x.spread_usd if sig > 0 else 0.0)
    slp, tpp = entry - sig * b["sl_atr"] * x.atr14, entry + sig * b["tp_atr"] * x.atr14
    risk = calculate_risk(SIDE[sig], entry, slp, tpp, x.spread_usd, exposure_oz)
    fam, act = identify_strategy(ind, sig)
    out.update(status="CANDIDATE" if pol["edge_validated"] else "EXPERIMENTAL", entry=_r(entry), stop_loss=_r(slp),
               take_profit=_r(tpp), sl_distance=_r(risk["sl_distance"]), tp_distance=_r(risk["tp_distance"]),
               risk_reward=_r(risk["risk_reward"]), probability=_r(p, 4), probability_failure=_r(1 - p, 4),
               strategy=fam, active_strategies=act, risk=risk,
               potential=calculate_potential_profit(p, risk, pol["fail_R"]))
    out["justification"] = (
        f"{lm.name} estima {p:.1%} de alcanzar el TP antes que el SL en {b['horizon']} velas (umbral {pol['threshold']:.1%}). "
        f"Tendencia {pred.trend_regime}, volatilidad {pred.vol_regime}, sesión {x.session}. "
        + (f"Reglas a favor: {', '.join(act)}. " if act else "Ninguna regla clásica coincide. ")
        + ("" if pol["edge_validated"] else "AVISO: esta política no demostró ventaja neta en validación; uso experimental."))
    if record:
        record_signal(out, x.atr14, b, history_path)
    return out


# ---------------------------------------------------------------- paper trading
def _read(path) -> pd.DataFrame:
    p = Path(path or HISTORY_FILE)
    if not p.exists():
        return pd.DataFrame(columns=COLS)
    return pd.read_csv(p, dtype={"signal_id": str, "outcome": object, "strategy": object})


def _write(d, path):
    p = Path(path or HISTORY_FILE); p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp"); d.to_csv(tmp, index=False); os.replace(tmp, p)


def record_signal(s: dict, atr: float, barriers: dict, path=None) -> bool:
    """Guarda la prediccion ANTES de conocer el resultado. Ignora identificadores repetidos."""
    d = _read(path)
    if (d.signal_id == s["signal_id"]).any():
        return False
    row = {k: s.get(k) for k in COLS}
    row.update(atr=float(atr), sl_atr=barriers["sl_atr"], tp_atr=barriers["tp_atr"], horizon_bars=barriers["horizon"],
               outcome="PENDING" if s["signal"] != "HOLD" else "NO_TRADE")
    new = pd.DataFrame([row], columns=COLS)
    _write(new if d.empty else pd.concat([d.astype(object), new.astype(object)], ignore_index=True), path)
    return True


def get_signal_history(status: str | None = None, path=None) -> pd.DataFrame:
    """Historial. status: 'PENDING', 'TP', 'SL', 'TIMEOUT', 'AMBIGUOUS', 'NO_TRADE' o None."""
    d = _read(path)
    return d if status is None else d[d.outcome == status].reset_index(drop=True)


def evaluate_completed_signals(market: pd.DataFrame, path=None) -> dict:
    """Resuelve senales pendientes con velas posteriores (salida de prepare_market_data).

    La entrada se ejecuta en la apertura de la vela siguiente y conserva las distancias de SL/TP,
    igual que en el backtest. Si no hay velas suficientes, la senal sigue PENDING. AMBIGUOUS =
    SL y TP en la misma vela; se contabiliza la cota pesimista (SL)."""
    d = _read(path).astype(object)
    c = load_config()["costs"]
    t = pd.DatetimeIndex(market.time)
    arr = [market[k].to_numpy(float) for k in ("open", "high", "low", "close", "spread_usd")]
    n, done = len(market), 0
    for i in d.index[d.outcome == "PENDING"]:
        pos = t.get_indexer([pd.Timestamp(d.at[i, "server_time"])])[0]
        if pos < 0 or pos + 1 >= n:
            continue
        H, av = int(d.at[i, "horizon_bars"]), n - 1 - pos
        atr = np.full(n, float(d.at[i, "atr"])); side = 1 if d.at[i, "signal"] == "BUY" else -1
        h = min(H, av)
        # _walk exige una vela adicional tras la ventana: se agrega una ficticia que nunca se evalua
        a = [np.r_[v, v[-1]] for v in arr]
        r = _walk(*a, np.r_[atr, atr[-1]], pos, side, float(d.at[i, "sl_atr"]), float(d.at[i, "tp_atr"]), h,
                  c["slippage_spread_fraction"], c["commission_usd_per_oz"])
        if r[0] == 0 and av < H:
            continue
        d.loc[i, ["outcome", "executed_entry", "exit_price", "pnl_usd_oz", "pnl_R", "duration_bars"]] = [
            OUTCOME[r[0]], _r(r[3]), _r(r[4]), _r(r[1], 4), _r(r[1] / (float(d.at[i, "sl_atr"]) * atr[0]), 4), int(r[2])]
        done += 1
    if done:
        _write(d, path)
    k = d[d.outcome.isin(["TP", "SL", "TIMEOUT", "AMBIGUOUS"])]
    R, usd = k.pnl_R.astype(float), k.pnl_usd_oz.astype(float)
    g, ls = R[R > 0].sum(), -R[R <= 0].sum()
    return {"newly_resolved": done, "resolved": len(k), "pending": int((d.outcome == "PENDING").sum()),
            "win_rate": float((R > 0).mean()) if len(k) else None,
            "profit_factor": float(g / ls) if ls > 0 else None,
            "expectancy_R": float(R.mean()) if len(k) else None,
            "net_R": float(R.sum()), "net_usd_oz": float(usd.sum()),
            "avg_duration_bars": float(k.duration_bars.astype(float).mean()) if len(k) else None}
