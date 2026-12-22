"""Variables predictivas. Regla unica: la fila t usa solo velas cerradas hasta t.

Las magnitudes de precio se expresan en ATR para que sean comparables entre un oro a
1.500 USD (2020) y uno a 5.000 USD (2026).
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from numba import njit
from src.configuration import load_config


@njit(cache=True)
def _structure(high, low, close, k):
    """Swings confirmados k velas despues, BOS, CHOCH y barridos de liquidez."""
    n = len(close)
    sh = np.full(n, np.nan); sl = np.full(n, np.nan)
    psh = np.full(n, np.nan); psl = np.full(n, np.nan)
    bos = np.zeros(n); choch = np.zeros(n); sweep = np.zeros(n); trend = np.zeros(n)
    csh = csl = ph = pl = np.nan
    tr = 0.0; used_h = used_l = True
    for i in range(n):
        # 1) ruptura/barrido contra niveles conocidos ANTES de esta vela
        if not np.isnan(csh):
            if close[i] > csh and not used_h:
                if tr >= 0: bos[i] = 1
                else: choch[i] = 1
                tr = 1.0; used_h = True
            elif high[i] > csh and close[i] < csh and not used_h:
                sweep[i] = -1            # barre maximos y cierra debajo: presion bajista
        if not np.isnan(csl):
            if close[i] < csl and not used_l:
                if tr <= 0: bos[i] = -1
                else: choch[i] = -1
                tr = -1.0; used_l = True
            elif low[i] < csl and close[i] > csl and not used_l:
                sweep[i] = 1
        # 2) el swing centrado en i-k se confirma al cerrar la vela i
        c = i - k
        if c >= k:
            ih = il = True
            for j in range(c - k, c + k + 1):
                if j != c:
                    if high[j] >= high[c]: ih = False
                    if low[j] <= low[c]: il = False
            if ih:
                ph = csh; csh = high[c]; used_h = close[i] > csh
            if il:
                pl = csl; csl = low[c]; used_l = close[i] < csl
        sh[i] = csh; sl[i] = csl; psh[i] = ph; psl[i] = pl; trend[i] = tr
    return sh, sl, psh, psl, bos, choch, sweep, trend


@njit(cache=True)
def _bars_since(x):
    out = np.empty(len(x)); c = 288.0
    for i in range(len(x)):
        c = 0.0 if x[i] != 0 else min(c + 1, 288.0)
        out[i] = c
    return out


def _ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def _wilder(s, n):
    return s.ewm(alpha=1 / n, adjust=False).mean()


def compute_indicators(m: pd.DataFrame) -> pd.DataFrame:
    """Indicadores en unidades originales (los usan estrategias, graficos y variables)."""
    k = load_config()["features"]["swing_k"]
    o, h, l, c = m.open, m.high, m.low, m.close
    x = m[["time", "time_utc", "time_ny", "open", "high", "low", "close", "tick_volume",
           "spread", "spread_usd"]].copy()
    for n in (9, 21, 50, 100, 200):
        x[f"ema{n}"] = _ema(c, n)
    d = c.diff().fillna(0.0)
    up, dn = _wilder(d.clip(lower=0), 14), _wilder(-d.clip(upper=0), 14)
    x["rsi14"] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    x["rsi14"] = x.rsi14.fillna(50.0)
    x["macd"] = _ema(c, 12) - _ema(c, 26)
    x["macd_signal"] = _ema(x.macd, 9)
    x["macd_hist"] = x.macd - x.macd_signal
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    x["tr"] = tr
    x["atr14"] = _wilder(tr, 14)
    x["bb_mid"] = c.rolling(20).mean()
    sd = c.rolling(20).std(ddof=0)
    x["bb_up"], x["bb_lo"], x["bb_sd"] = x.bb_mid + 2 * sd, x.bb_mid - 2 * sd, sd
    x["don_hi"], x["don_lo"] = h.rolling(48).max().shift(), l.rolling(48).min().shift()
    s = _structure(h.to_numpy(), l.to_numpy(), c.to_numpy(), k)
    for name, v in zip(["swing_high", "swing_low", "prev_swing_high", "prev_swing_low",
                        "bos", "choch", "sweep", "structure_trend"], s):
        x[name] = v
    # FVG de 3 velas, minimo 0.25 ATR; se conoce al cerrar la tercera
    a = x.atr14
    x["fvg"] = np.where(l - h.shift(2) > 0.25 * a, 1.0, np.where(l.shift(2) - h > 0.25 * a, -1.0, 0.0))
    x["fvg_top"] = np.where(x.fvg > 0, l, np.where(x.fvg < 0, l.shift(2), np.nan))
    x["fvg_bot"] = np.where(x.fvg > 0, h.shift(2), np.where(x.fvg < 0, h, np.nan))
    # Patrones de velas
    rng = (h - l).replace(0, np.nan); body = (c - o).abs()
    uw, lw = h - np.maximum(o, c), np.minimum(o, c) - l
    pb = (c - o).shift()
    x["engulfing"] = np.where((c > o) & (pb < 0) & (c >= o.shift()) & (o <= c.shift()) & (body > pb.abs()), 1.0,
                     np.where((c < o) & (pb > 0) & (c <= o.shift()) & (o >= c.shift()) & (body > pb.abs()), -1.0, 0.0))
    x["doji"] = (body <= 0.1 * rng).astype(float)
    down_pin = (lw >= 0.6 * rng) & (body <= 0.3 * rng)
    up_pin = (uw >= 0.6 * rng) & (body <= 0.3 * rng)
    x["pin_bar"] = np.where(down_pin, 1.0, np.where(up_pin, -1.0, 0.0))
    drop = c.shift() - c.shift(6)
    x["hammer"] = (down_pin & (drop < 0)).astype(float)
    x["shooting_star"] = (up_pin & (drop > 0)).astype(float)
    # Sesiones en hora local real: Londres 08-17 (Londres), Nueva York 08-17 (Nueva York)
    lon = x.time_utc.dt.tz_convert("Europe/London")
    lh, nh = lon.dt.hour + lon.dt.minute / 60, x.time_ny.dt.hour + x.time_ny.dt.minute / 60
    il, iny = (lh >= 8) & (lh < 17), (nh >= 8) & (nh < 17)
    x["session"] = np.select([il & iny, il, iny], ["Overlap", "London", "NewYork"], "Asia")
    x["ny_hour"], x["london_hour"] = nh, lh
    # Rango asiatico del dia de negociacion (dia de servidor), hasta la apertura de Londres
    day = x.time.dt.normalize()
    asia = (lh < 8) | (lh >= 20)
    x["asia_hi"] = h.where(asia).groupby(day).cummax().groupby(day).ffill()
    x["asia_lo"] = l.where(asia).groupby(day).cummin().groupby(day).ffill()
    # Rango de apertura de Nueva York: 09:30-10:00
    orb = (nh >= 9.5) & (nh < 10)
    x["orb_hi"] = h.where(orb).groupby(day).cummax().groupby(day).ffill()
    x["orb_lo"] = l.where(orb).groupby(day).cummin().groupby(day).ffill()
    x["day_open"] = o.groupby(day).transform("first")
    x["server_day"] = day
    return x


def regimes(x: pd.DataFrame) -> pd.DataFrame:
    """Regimen de tendencia y de volatilidad (causales)."""
    sep = (x.ema50 - x.ema200) / x.atr14
    slope = (x.ema50 - x.ema50.shift(12)) / x.atr14
    tr = np.select([(sep > 1) & (slope > 0), (sep < -1) & (slope < 0)], ["Bullish", "Bearish"], "Ranging")
    pct = (x.atr14 / x.close).rolling(1000, min_periods=200).rank(pct=True)
    vol = np.select([pct > 0.8, pct < 0.2], ["High", "Low"], "Normal")
    return pd.DataFrame({"trend_regime": tr, "vol_regime": vol, "atr_pctile": pct}, index=x.index)


def calculate_features(market: pd.DataFrame, indicators: pd.DataFrame | None = None) -> pd.DataFrame:
    """Matriz de variables alineada con `market` (salida de prepare_market_data)."""
    x = compute_indicators(market) if indicators is None else indicators
    a, c = x.atr14, x.close
    r = regimes(x)
    f = pd.DataFrame(index=x.index)
    # Tendencia
    for n in (9, 21, 50, 100, 200):
        f[f"dist_ema{n}"] = (c - x[f"ema{n}"]) / a
    for n, q in ((9, 3), (21, 6), (50, 12), (200, 48)):
        f[f"slope_ema{n}"] = (x[f"ema{n}"] - x[f"ema{n}"].shift(q)) / a
    f["ema9_21"], f["ema21_50"], f["ema50_200"] = (x.ema9 - x.ema21) / a, (x.ema21 - x.ema50) / a, (x.ema50 - x.ema200) / a
    # Momentum
    f["rsi14"] = x.rsi14
    f["macd_atr"], f["macd_hist_atr"] = x.macd / a, x.macd_hist / a
    for n in (1, 3, 6, 12, 24, 48, 288):
        f[f"mom_{n}"] = (c - c.shift(n)) / a
    f["roc_12"] = c.pct_change(12) * 100
    # Volatilidad
    f["atr_pct"] = a / c * 100
    f["atr_pctile"] = r.atr_pctile
    f["bb_pos"] = (c - x.bb_mid) / (2 * x.bb_sd).replace(0, np.nan)
    f["bb_width_atr"] = 4 * x.bb_sd / a
    f["bb_width_rel"] = x.bb_sd / x.bb_sd.rolling(288, min_periods=100).mean()
    f["range_atr"] = (x.high - x.low) / a
    f["tr_ratio"] = x.tr.rolling(6).mean() / x.tr.rolling(48).mean()
    f["ret_std_48"] = c.pct_change().rolling(48).std() * 1e4
    # Estructura
    f["dist_swing_high"] = ((x.swing_high - c) / a).clip(-20, 20)
    f["dist_swing_low"] = ((c - x.swing_low) / a).clip(-20, 20)
    f["hh"] = np.sign(x.swing_high - x.prev_swing_high)
    f["ll"] = np.sign(x.swing_low - x.prev_swing_low)
    f["structure_trend"] = x.structure_trend
    for n in ("bos", "choch", "sweep", "fvg"):
        f[f"{n}_sum12"] = x[n].rolling(12).sum()
        f[f"{n}_since"] = _bars_since(x[n].to_numpy())
    f["dist_don_hi"], f["dist_don_lo"] = (x.don_hi - c) / a, (c - x.don_lo) / a
    f["dist_asia_hi"] = ((c - x.asia_hi) / a).clip(-30, 30)
    f["dist_asia_lo"] = ((c - x.asia_lo) / a).clip(-30, 30)
    f["dist_day_open"] = ((c - x.day_open) / a).clip(-40, 40)
    # Velas
    rng = (x.high - x.low).replace(0, np.nan)
    f["body_atr"] = (c - x.open) / a
    f["body_ratio"] = ((c - x.open).abs() / rng).fillna(0)
    f["upper_wick"] = ((x.high - np.maximum(x.open, c)) / rng).fillna(0)
    f["lower_wick"] = ((np.minimum(x.open, c) - x.low) / rng).fillna(0)
    for n in ("engulfing", "doji", "pin_bar", "hammer", "shooting_star"):
        f[n] = x[n]
    # Contexto
    f["hour_sin"], f["hour_cos"] = np.sin(2 * np.pi * x.ny_hour / 24), np.cos(2 * np.pi * x.ny_hour / 24)
    f["dow"] = x.time.dt.dayofweek.astype(float)
    for s in ("Asia", "London", "Overlap", "NewYork"):
        f[f"sess_{s.lower()}"] = (x.session == s).astype(float)
    f["trend_regime"] = r.trend_regime.map({"Bullish": 1.0, "Bearish": -1.0, "Ranging": 0.0})
    v = x.tick_volume
    f["vol_rel"] = np.log((v + 1) / (v.rolling(288, min_periods=50).mean() + 1)).fillna(0)
    f["spread_atr"] = (x.spread_usd / a).clip(upper=5)
    return f.astype("float64")
