"""Triple barrera y simulador comun. Las etiquetas y TODOS los backtests usan este codigo.

Convencion de precios: las velas MT5 son BID. BUY entra a ASK y sale a BID; SELL entra a
BID y sale a ASK. La entrada ocurre en la apertura de la vela siguiente a la senal.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from numba import njit

TP, SL, TIMEOUT, AMBIGUOUS, INVALID = 1, -1, 0, 2, -9
OUTCOME = {1: "TP", -1: "SL", 0: "TIMEOUT", 2: "AMBIGUOUS", -9: "INVALID"}


@njit(cache=True)
def _walk(o, h, l, c, sp, atr, t, side, slm, tpm, H, slip, comm):
    """Una operacion. Devuelve (resultado, pnl USD/oz, velas, entrada, salida, MFE, MAE)."""
    n = len(c)
    if t + H >= n or not (atr[t] > 0):
        return -9, np.nan, 0, np.nan, np.nan, np.nan, np.nan
    e = t + 1
    if side > 0:
        ent = o[e] + sp[e] + slip * sp[e]; sl = ent - slm * atr[t]; tp = ent + tpm * atr[t]
    else:
        ent = o[e] - slip * sp[e]; sl = ent + slm * atr[t]; tp = ent - tpm * atr[t]
    mfe = mae = 0.0
    for j in range(e, e + H):
        if side > 0:
            op, fav, adv = o[j], h[j], l[j]
            mfe = max(mfe, fav - ent); mae = max(mae, ent - adv)
            gsl, gtp, hs, ht = op <= sl, op >= tp, adv <= sl, fav >= tp
        else:
            op, fav, adv = o[j] + sp[j], l[j] + sp[j], h[j] + sp[j]
            mfe = max(mfe, ent - fav); mae = max(mae, adv - ent)
            gsl, gtp, hs, ht = op >= sl, op <= tp, adv >= sl, fav <= tp
        res = -99; ex = 0.0
        if j > e and gsl: res = -1; ex = op                 # hueco: se ejecuta peor que el SL
        elif j > e and gtp: res = 1; ex = tp                # hueco a favor: se acredita solo el TP
        elif hs and ht: res = 2; ex = sl                    # orden desconocido: cota pesimista
        elif hs: res = -1; ex = sl
        elif ht: res = 1; ex = tp
        if res != -99:
            if res != 1: ex -= side * slip * sp[j]
            return res, side * (ex - ent) - comm, j - e + 1, ent, ex, mfe, mae
    j = e + H - 1
    ex = c[j] - slip * sp[j] if side > 0 else c[j] + sp[j] + slip * sp[j]
    return 0, side * (ex - ent) - comm, H, ent, ex, mfe, mae


@njit(cache=True)
def _all(o, h, l, c, sp, atr, side, slm, tpm, H, slip, comm):
    n = len(c)
    res = np.empty(n, np.int64); pnl = np.empty(n); bars = np.empty(n, np.int64)
    mfe = np.empty(n); mae = np.empty(n)
    for t in range(n):
        res[t], pnl[t], bars[t], _, _, mfe[t], mae[t] = _walk(o, h, l, c, sp, atr, t, side, slm, tpm, H, slip, comm)
    return res, pnl, bars, mfe, mae


@njit(cache=True)
def _sequential(o, h, l, c, sp, atr, sig, slm, tpm, H, slip, comm):
    n = len(c); out = []; free = 0
    for t in range(n):
        if sig[t] == 0 or t < free: continue
        r = _walk(o, h, l, c, sp, atr, t, sig[t], slm, tpm, H, slip, comm)
        if r[0] == -9: continue
        out.append((float(t), float(sig[t]), float(r[0]), r[1], float(r[2]), r[3], r[4]))
        free = t + r[2]                 # nueva senal admisible al cierre de la vela de salida
    return out


def _arr(m):
    return [m[k].to_numpy(float) for k in ("open", "high", "low", "close", "spread_usd", "atr14")]


def outcomes(m, side, sl, tp, horizon, slip=0.25, comm=0.0) -> pd.DataFrame:
    """Resultado de abrir una operacion en CADA vela (base del etiquetado)."""
    r = _all(*_arr(m), side, sl, tp, horizon, slip, comm)
    return pd.DataFrame(dict(zip(["result", "pnl", "bars", "mfe", "mae"], r)), index=m.index)


def tradable_mask(m, horizon: int) -> np.ndarray:
    """Regla horaria conocida de antemano: la operacion debe caber antes del cierre diario
    (24:00 servidor). Los cierres anticipados por festivo NO se filtran: se simulan con su hueco."""
    mins = m.time.dt.hour * 60 + m.time.dt.minute
    return (mins + 5 * (horizon + 1) <= 1440).to_numpy()


def triple_barrier_labels(m, sl, tp, horizon, slip=0.25, comm=0.0) -> pd.DataFrame:
    """1=BUY (el largo toca TP antes que SL), 2=SELL, 0=HOLD, -1=excluida.

    Se excluye: sin futuro suficiente, fuera de horario o vela que toca SL y TP a la vez."""
    L, S = outcomes(m, 1, sl, tp, horizon, slip, comm), outcomes(m, -1, sl, tp, horizon, slip, comm)
    y = np.zeros(len(m), int)
    lw, sw = (L.result == TP).to_numpy(), (S.result == TP).to_numpy()
    both = lw & sw
    y[lw] = 1; y[sw] = 2
    y[both] = np.where(L.bars[both] <= S.bars[both], 1, 2)
    amb = ((L.result == AMBIGUOUS) & ~sw) | ((S.result == AMBIGUOUS) & ~lw)
    y[amb.to_numpy()] = -1
    y[(L.result == INVALID).to_numpy() | ~tradable_mask(m, horizon)] = -1
    return pd.DataFrame({"label": y, "long_result": L.result, "short_result": S.result,
                         "long_pnl": L.pnl, "short_pnl": S.pnl, "long_bars": L.bars, "short_bars": S.bars,
                         "long_mfe": L.mfe, "long_mae": L.mae, "short_mfe": S.mfe, "short_mae": S.mae,
                         "ambiguous": amb}, index=m.index)


def backtest(m, signal, sl, tp, horizon, slip=0.25, comm=0.0) -> pd.DataFrame:
    """Una posicion a la vez. `signal` en {-1,0,1}, decidida al cierre de cada vela."""
    sig = np.where(tradable_mask(m, horizon), np.nan_to_num(np.asarray(signal, float)), 0).astype(np.int64)
    r = _sequential(*_arr(m), sig, sl, tp, horizon, slip, comm)
    t = pd.DataFrame(r, columns=["bar", "side", "result", "pnl", "bars", "entry", "exit"])
    t[["bar", "side", "result", "bars"]] = t[["bar", "side", "result", "bars"]].astype(int)
    i = t.bar.to_numpy()
    t["time"] = m.time.to_numpy()[i]
    t["session"] = m.session.to_numpy()[i] if "session" in m else ""
    t["risk"] = sl * m.atr14.to_numpy()[i]
    t["R"] = t.pnl / t.risk
    t["ret_pct"] = t.pnl / t.entry * 100
    return t


def trade_metrics(t: pd.DataFrame, days: pd.Series | None = None) -> dict:
    """Metricas financieras netas de costes. `days`: calendario completo para Sharpe/Sortino."""
    if len(t) == 0:
        return {"trades": 0}
    w, ls = t.R[t.pnl > 0], t.R[t.pnl <= 0]
    eq = np.r_[0, t.R.cumsum()]
    d = t.groupby(t.time.dt.normalize()).R.sum()
    if days is not None:
        d = d.reindex(pd.DatetimeIndex(days).normalize().unique(), fill_value=0.0)
    down = np.sqrt((np.minimum(d, 0) ** 2).mean())
    se = t.R.std() / np.sqrt(len(t)) if len(t) > 1 else np.nan
    return {"trades": len(t), "win_rate": len(w) / len(t), "tp_rate": (t.result == 1).mean(),
            "profit_factor": w.sum() / -ls.sum() if ls.sum() < 0 else np.nan,
            "expectancy_R": t.R.mean(), "exp_ci95": 1.96 * se, "t_stat": t.R.mean() / se if se else np.nan,
            "net_R": t.R.sum(), "net_usd_oz": t.pnl.sum(), "net_pct_sum": t.ret_pct.sum(),
            "avg_win_R": w.mean(), "avg_loss_R": ls.mean(),
            "max_dd_R": (np.maximum.accumulate(eq) - eq).max(),
            "sharpe": d.mean() / d.std() * np.sqrt(252) if d.std() > 0 else np.nan,
            "sortino": d.mean() / down * np.sqrt(252) if down > 0 else np.nan,
            "ambiguous": int((t.result == 2).sum())}
