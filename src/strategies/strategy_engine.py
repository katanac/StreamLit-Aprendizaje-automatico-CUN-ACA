"""Estrategias algoritmicas basadas en reglas. Cada una devuelve {-1,0,1} al cierre de la vela."""
from __future__ import annotations
import numpy as np
import pandas as pd

FAMILY = {}
_REG = {}


def _strategy(name, family):
    def deco(fn):
        _REG[name] = fn; FAMILY[name] = family
        return fn
    return deco


def _sig(buy, sell):
    return np.where(buy, 1, np.where(sell, -1, 0))


def _cross_up(a, b):
    return (a > b) & (a.shift() <= b.shift())


def _first(cond, day):
    """Primera vez que se cumple la condicion en cada dia de negociacion."""
    return cond & (cond.astype(int).groupby(day).cumsum() == 1)


@_strategy("EMA Cross", "Trend Following")
def ema_cross(x):
    return _sig(_cross_up(x.ema9, x.ema21) & (x.close > x.ema200), _cross_up(x.ema21, x.ema9) & (x.close < x.ema200))


@_strategy("Trend Pullback", "Trend Following")
def pullback(x):
    up = (x.ema21 > x.ema50) & (x.ema50 > x.ema200); dn = (x.ema21 < x.ema50) & (x.ema50 < x.ema200)
    return _sig(up & (x.low <= x.ema21) & (x.close > x.ema21) & (x.close > x.open) & (x.close.shift() < x.ema9.shift()),
                dn & (x.high >= x.ema21) & (x.close < x.ema21) & (x.close < x.open) & (x.close.shift() > x.ema9.shift()))


@_strategy("Momentum 1h", "Trend Following")
def momentum(x):
    m = (x.close - x.close.shift(12)) / x.atr14
    return _sig((m > 3) & (m.shift() <= 3), (m < -3) & (m.shift() >= -3))


@_strategy("Donchian Breakout", "Breakout")
def donchian(x):
    return _sig((x.close > x.don_hi) & (x.close.shift() <= x.don_hi.shift()),
                (x.close < x.don_lo) & (x.close.shift() >= x.don_lo.shift()))


@_strategy("NY Opening Range Breakout", "Breakout")
def orb(x):
    w = (x.ny_hour >= 10) & (x.ny_hour < 13)
    return _sig(_first(w & (x.close > x.orb_hi), x.server_day), _first(w & (x.close < x.orb_lo), x.server_day))


@_strategy("False Breakout", "Breakout")
def false_breakout(x):
    b = (x.close.shift() > x.don_hi.shift()) & (x.close < x.don_hi.shift())
    s = (x.close.shift() < x.don_lo.shift()) & (x.close > x.don_lo.shift())
    return _sig(s, b)


@_strategy("Bollinger + RSI Reversion", "Mean Reversion")
def bollinger(x):
    return _sig((x.close.shift() < x.bb_lo.shift()) & (x.close > x.bb_lo) & (x.rsi14.shift() < 30),
                (x.close.shift() > x.bb_up.shift()) & (x.close < x.bb_up) & (x.rsi14.shift() > 70))


@_strategy("Impulse Reversal", "Mean Reversion")
def impulse(x):
    z = (x.close - x.ema50) / x.atr14
    return _sig((z < -4) & (x.close > x.open), (z > 4) & (x.close < x.open))


@_strategy("Break of Structure", "Price Action")
def bos(x):
    return x.bos.to_numpy(int)


@_strategy("Change of Character", "Price Action")
def choch(x):
    return x.choch.to_numpy(int)


@_strategy("Liquidity Sweep", "Price Action")
def sweep(x):
    return x.sweep.to_numpy(int)


@_strategy("FVG Retest", "Price Action")
def fvg(x):
    top, bot, s = x.fvg_top.ffill(limit=12), x.fvg_bot.ffill(limit=12), x.fvg.replace(0, np.nan).ffill(limit=12)
    return _sig((s > 0) & (x.fvg == 0) & (x.low <= top) & (x.close > top) & (x.low.shift() > top.shift()),
                (s < 0) & (x.fvg == 0) & (x.high >= bot) & (x.close < bot) & (x.high.shift() < bot.shift()))


@_strategy("Order Block Retest", "Price Action")
def order_block(x):
    # Ultima vela contraria previa a un BOS/CHOCH; se opera el primer retorno a su rango en 36 velas
    down, up = x.close < x.open, x.close > x.open
    ev = x.bos + x.choch
    t_b = x.high.where(down).ffill(limit=12).where(ev > 0).ffill(limit=36)
    b_s = x.low.where(up).ffill(limit=12).where(ev < 0).ffill(limit=36)
    return _sig((ev == 0) & (x.low <= t_b) & (x.close > t_b) & (x.low.shift() > t_b.shift()),
                (ev == 0) & (x.high >= b_s) & (x.close < b_s) & (x.high.shift() < b_s.shift()))


@_strategy("ATR Breakout", "Volatility")
def atr_breakout(x):
    b = (x.close - x.open) / x.atr14.shift()
    return _sig(b > 2, b < -2)


@_strategy("Bollinger Squeeze", "Volatility")
def squeeze(x):
    w = x.bb_sd / x.bb_sd.rolling(288, min_periods=100).mean()
    sq = w.shift().rolling(6).min() < 0.5
    return _sig(sq & (x.close > x.bb_up) & (x.close.shift() <= x.bb_up.shift()),
                sq & (x.close < x.bb_lo) & (x.close.shift() >= x.bb_lo.shift()))


@_strategy("Asian Range Breakout", "Session")
def asia(x):
    w = (x.london_hour >= 8) & (x.london_hour < 12)
    return _sig(_first(w & (x.close > x.asia_hi), x.server_day), _first(w & (x.close < x.asia_lo), x.server_day))


@_strategy("London-NY Momentum", "Session")
def overlap(x):
    # Direccion del dia al cierre de la primera media hora de Nueva York (08:00-08:30)
    m = (x.close - x.day_open) / x.atr14
    w = (x.time_ny.dt.hour == 8) & (x.time_ny.dt.minute == 25)
    return _sig(w & (m > 2), w & (m < -2))


def run_strategies(ind: pd.DataFrame) -> pd.DataFrame:
    """Senales de todas las estrategias para cada vela."""
    return pd.DataFrame({k: np.asarray(f(ind), dtype=np.int8) for k, f in _REG.items()}, index=ind.index)


def identify_strategy(ind: pd.DataFrame, side: int, lookback: int = 3) -> tuple[str, list[str]]:
    """Reglas activas en las ultimas velas a favor de `side`. Es descripcion, no probabilidad."""
    s = run_strategies(ind.tail(400)).tail(lookback)
    act = [k for k in s if (s[k] == side).any()]
    return (FAMILY[act[0]], act) if act else ("Model Only", [])
