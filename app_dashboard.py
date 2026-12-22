"""QUANTIX FinTech - dashboard. Ejecutar:  python -m streamlit run app_dashboard.py

Todas las cifras salen de los modelos y de reports/. Sin MT5 usa velas historicas de demostracion y lo indica.
No envia ordenes."""
import html, inspect, json, threading, time, warnings
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

try:
    import MetaTrader5 as mt5
except ImportError:
    mt5 = None

from streamlit_integration import (calculate_risk, evaluate_completed_signals, generate_signal, get_signal_history,
                                   load_models, predict_market, prepare_market_data)
from src.configuration import load_config, load_production
from src.features.feature_engineering import compute_indicators, regimes
from src.signal_engine.policy import decide
from src.strategies.strategy_engine import FAMILY, run_strategies
from src.validation.simulator import _walk

warnings.filterwarnings("ignore", message="obj.round")
ROOT = Path(__file__).resolve().parent
SYMBOL, BARS, TZ = "XAUUSD", 2500, "America/Bogota"
KEYS = {"xgboost": "XGBoost", "random_forest": "Random Forest", "mlp": "MLP (Neuronal)"}
GREEN, RED, BLUE, YELLOW, PINK, PURPLE, MUTED, LINE = "#16e07a", "#ff4d5e", "#2f8bff", "#ffc93c", "#ff2fb3", "#8b5cf6", "#93a1bd", "#1d2742"
TREND = {"Bullish": ("Tendencia Alcista", GREEN), "Bearish": ("Tendencia Bajista", RED), "Ranging": ("Lateral", YELLOW)}
VOL = {"High": "Alta", "Normal": "Normal", "Low": "Baja"}
SESSION = {"Overlap": ("Londres - Nueva York", "Solapamiento"), "London": ("Londres", "Sesión europea"), "NewYork": ("Nueva York", "Sesión americana"), "Asia": ("Asia", "Sesión asiática")}

st.set_page_config(page_title="Quantix FinTech", page_icon="📈", layout="wide", initial_sidebar_state="expanded")
CFG = st.session_state.setdefault("cfg", {"model": load_production()["selected_model"], "source": "Automática", "capital": 100_000, "risk": 0.5, "refresh": 5, "record": False})

# ------------------------------------------------------------------ estilo
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html,body,.stApp,.stApp button,.stApp input{font-family:'Inter',sans-serif}
.stApp{background:#050a18;color:#e8eefb}
header[data-testid="stHeader"]{background:transparent;height:2.2rem}
.block-container{padding:1.1rem 1.4rem 2rem;max-width:1760px}
h1,h2,h3,h4,p,label,li{color:#e8eefb}
[data-testid="stSidebar"]{background:#070d1f;border-right:1px solid #18223c}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.45rem}
[data-testid="stSidebar"] [data-testid^="stBaseButton"]{justify-content:flex-start;border:0;background:transparent;color:#c6d0e6;padding:.42rem .8rem;border-radius:8px}
[data-testid="stSidebar"] button:hover{background:#121b35;color:#fff}
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]{background:linear-gradient(90deg,#4c2a9e,#3a2380);color:#fff}
.st-key-refresh button{justify-content:center!important;background:linear-gradient(90deg,#8b5cf6,#6d35e8)!important;color:#fff!important;margin-top:.4rem}
[data-baseweb="select"]>div,[data-testid="stSelectbox"] [role="group"],[data-testid="stSelectbox"] div:has(>input),[data-testid="stDateInput"] [role="group"],[data-testid="stDateInput"]>div>div,[data-testid="stNumberInput"]>div>div,[data-testid="stDateInput"] input,[data-testid="stNumberInput"] input,[data-baseweb="input"]{background:#0c142a!important;color:#e8eefb!important;border-color:#26324f!important}
[class*="st-key-card"]{background:linear-gradient(160deg,#0b1329,#080e20);border:1px solid #1f2a48;border-radius:12px;padding:.85rem 1rem}
[data-testid="stMarkdownContainer"]{margin-bottom:0!important}[data-testid="stMarkdownContainer"] p{margin-bottom:0}
[data-testid="stSidebar"] [class*="st-key-nav"] button>div,[data-testid="stSidebar"] [class*="st-key-nav"] button>div>span{justify-content:flex-start!important;width:100%;text-align:left}
[data-testid="stSidebar"] hr{margin:.5rem 0}[data-testid="stAppDeployButton"]{display:none}
[data-testid="stMain"] [data-testid="stVerticalBlock"]{gap:.8rem}
.t{font-weight:700;font-size:15.5px;color:#f3f6ff;margin-bottom:.35rem}.t small{color:#93a1bd;font-weight:500;font-size:12px}
.top{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;border-bottom:1px solid #18223c;padding-bottom:.7rem;margin-bottom:.2rem}
.top h1{font-size:27px;font-weight:800;margin:0;padding:0}.top .s{color:#c1cbe0;font-size:14.5px}
.pill{display:inline-block;border-radius:20px;padding:5px 14px;font-size:13px;font-weight:600}
.cards{display:grid;grid-template-columns:1.65fr 1fr 1fr 1.15fr;gap:14px}
.card{background:linear-gradient(160deg,#0b1329,#080e20);border:1px solid #1f2a48;border-radius:12px;padding:13px 17px;display:flex;align-items:center;gap:14px;min-height:84px}
.card .l{font-size:12.5px;color:#b5c0d8}.card .v{font-size:19px;font-weight:700}.card .m{font-size:12px;color:#93a1bd}
.ic{width:46px;height:46px;border-radius:10px;background:#0f1a36;display:flex;align-items:center;justify-content:center;flex:none}
.px{margin-left:auto;text-align:right}.px b{font-size:23px;white-space:nowrap}
.sig{border-radius:9px;text-align:center;padding:12px;font-size:23px;font-weight:800;color:#fff;margin:.15rem 0 .5rem}
.g{display:grid;gap:9px;margin-bottom:9px}.b{background:#0a1226;border:1px solid #1f2a48;border-radius:9px;padding:9px 3px;text-align:center}
.b .l{font-size:clamp(10px,.72vw,11.5px);white-space:nowrap;color:#c1cbe0}.b{overflow:hidden}.b .v{font-size:clamp(13px,1.02vw,17px);font-weight:700;margin-top:3px;white-space:nowrap}
.kv{border:1px solid #1f2a48;border-radius:9px;padding:2px 12px}.kv div{display:flex;gap:12px;padding:8px 0;border-bottom:1px solid #18223c;font-size:13px}.kv div:last-child{border:0}.kv span:first-child{color:#b5c0d8;flex:0 0 38%}
.w{overflow-x:auto}table.q{width:100%;border-collapse:collapse;font-size:12.5px;margin:0}table.q th,table.q td{border-left:0!important;border-right:0!important;border-top:0!important}table.q th{color:#b5c0d8;font-weight:500;padding:7px 4px;text-align:center;border-bottom:1px solid #18223c;white-space:nowrap}
table.q td{padding:7px 4px;text-align:center;border-bottom:1px solid #121b33;white-space:nowrap}table.q td:first-child,table.q th:first-child{text-align:left}table.q tr.on td{background:#0b3a2a;color:#5ff0a8;font-weight:600}
.tag{border-radius:6px;padding:3px 9px;font-size:12px;font-weight:600;display:inline-block;min-width:52px}
.bar{height:8px;border-radius:4px;background:#17213c;overflow:hidden}.bar i{display:block;height:100%}
.note{font-size:12.5px;color:#93a1bd;margin-top:.4rem}
.warn{border:1px solid #5c4713;background:#1f190a;color:#ffd97a;border-radius:9px;padding:9px 13px;font-size:13px}
@media(max-width:1100px){.cards{grid-template-columns:1fr 1fr}}@media(max-width:640px){.cards{grid-template-columns:1fr}}
</style>""", unsafe_allow_html=True)

def H(s): st.markdown(s, unsafe_allow_html=True)
_W = {"width": "stretch"} if "width" in inspect.signature(st.button).parameters else {"use_container_width": True}
_WP = {"width": "stretch"} if "width" in inspect.signature(st.plotly_chart).parameters else {"use_container_width": True}
def plot(f, key): st.plotly_chart(f, theme=None, key=key, config={"displaylogo": False, "modeBarButtonsToRemove": ["select2d", "lasso2d"]}, **_WP)
def card(k): return st.container(key=f"card_{k}")
def title(t, sub=""): H(f'<div class="t">{t} <small>{sub}</small></div>')
def tag(t, bg, fg="#fff"): return f'<span class="tag" style="background:{bg};color:{fg}">{t}</span>'
def num(v, d=2, plus=False): return "—" if v is None or pd.isna(v) else f"{v:{'+' if plus else ''},.{d}f}"
def pct(v, d=1, plus=False): return "—" if v is None or pd.isna(v) else f"{v*100:{'+' if plus else ''}.{d}f}%"
def color(v): return MUTED if v is None or pd.isna(v) else GREEN if v > 0 else RED if v < 0 else "#e8eefb"
def box(l, v, c="#ffffff"): return f'<div class="b"><div class="l">{l}</div><div class="v" style="color:{c}">{v}</div></div>'
def grid(items, n): return f'<div class="g" style="grid-template-columns:repeat({n},minmax(0,1fr))">{"".join(items)}</div>'
def table(head, rows, on=None): return '<div class="w"><table class="q"><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(f'<tr class="{"on" if i == on else ""}">' + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for i, r in enumerate(rows)) + "</table></div>"
def svg(path, c, s=26): return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{path}</svg>'
PULSE, TRENDI, GLOBE = '<path d="M2 12h4l3-8 5 16 3-8h5"/>', '<path d="M4 20v-5M10 20v-8M16 20v-6M21 20V9M3 9l6-5 5 4 7-6"/>', '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>'
GOLD = '<svg width="42" height="34" viewBox="0 0 42 34"><g stroke="#8a5a00" stroke-width=".8"><path d="M12 14l4-10h11l4 10z" fill="#ffd45e"/><path d="M1 30l4-12h13l3 12z" fill="#ffc02e"/><path d="M21 30l3-12h13l4 12z" fill="#f2a900"/></g></svg>'
def layout(f, h, **k): f.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=h, margin=dict(l=8, r=8, t=8, b=8), font=dict(family="Inter", size=12, color="#c6d0e6"), hovermode="x unified", **k); f.update_xaxes(gridcolor=LINE, zeroline=False); f.update_yaxes(gridcolor=LINE, zeroline=False); return f

# ------------------------------------------------------------------ datos
@st.cache_resource(show_spinner="Cargando modelos…")
def models(): return load_models()
@st.cache_resource
def mt5_lock(): return threading.Lock()
@st.cache_data
def metrics(): return json.loads((ROOT / "reports/metrics.json").read_text(encoding="utf-8"))
@st.cache_data
def trades(k): return pd.read_csv(ROOT / f"reports/oos_trades_{k}.csv", parse_dates=["time"])
@st.cache_data
def report(name): p = ROOT / "reports" / name; return pd.read_csv(p) if p.exists() else pd.DataFrame()

def server_offset():
    """Reloj del servidor = Nueva York + 7 h. Horas respecto a UTC."""
    return pd.Timestamp.now("America/New_York").utcoffset().total_seconds() / 3600 + load_config()["data"]["server_minus_newyork_hours"]

def from_mt5():
    if mt5 is None: return None, "La librería MetaTrader5 no está instalada."
    with mt5_lock():
        if not mt5.initialize(): return None, f"MT5 no responde: {mt5.last_error()}"
        if not mt5.symbol_select(SYMBOL, True): return None, f"{SYMBOL} no está disponible en MT5."
        tick, rates = mt5.symbol_info_tick(SYMBOL), mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M5, 1, BARS)   # 1 = ultima vela cerrada
    if tick is None or rates is None or len(rates) < 1500: return None, "MT5 no entregó la cotización o las 1.500 velas necesarias."
    now = time.time(); utc = abs(tick.time - now) < 120                 # MT5 entrega hora de SERVIDOR; se comprueba con el tick
    age = now - tick.time + (0 if utc else server_offset() * 3600)
    c = pd.DataFrame(rates); c["time"] = pd.to_datetime(c["time"], unit="s", utc=True)
    return {"candles": c, "bid": float(tick.bid), "ask": float(tick.ask), "basis": "utc" if utc else "server", "state": "live" if age < 180 else "closed", "error": ""}, ""

def market():
    err = "Fuente configurada en demostración."
    if CFG["source"] == "Automática":
        d, err = from_mt5()
        if d: return d
    p = ROOT / "data/processed/demo_candles_m5.csv"
    if not p.exists(): st.error(f"{err} Tampoco existe {p.name}."); st.stop()
    c = pd.read_csv(p); s = float(c.spread.iloc[-1]) * load_config()["instrument"]["point"]; b = float(c.close.iloc[-1])
    return {"candles": c, "bid": b, "ask": b + s, "basis": "server", "state": "demo", "error": err}

@st.cache_data(max_entries=6, show_spinner="Analizando el mercado…")
def analyse(stamp, basis, _candles):
    """Todo lo que depende de las velas cerradas; se recalcula solo cuando llega una vela nueva."""
    m = prepare_market_data(_candles, basis); x = compute_indicators(m); rg = regimes(x).iloc[-1]; prod = load_production(); b = prod["barriers"]; HZ = b["horizon"]; M = models()
    sig = {k: generate_signal(m, k, M) for k in KEYS}; n = len(m); last = n - 1499; hist = []; cost = load_config()["costs"]
    arr = [np.r_[m[c].to_numpy(float), m[c].iloc[-1]] for c in ("open", "high", "low", "close", "spread_usd")]; atr = np.r_[x.atr14.to_numpy(float), x.atr14.iloc[-1]]
    for k in KEYS:                                                       # la misma politica aplicada a las velas recientes, una operacion a la vez
        p = predict_market(m, k, M, last=last); t0 = n - len(p); s = decide(p[["prob_hold", "prob_buy", "prob_sell"]].to_numpy(), x.iloc[t0:], prod["policies"][k], HZ)[0]; free = t0
        for t in t0 + np.flatnonzero(s):
            if t < free: continue
            side, h, a = int(s[t - t0]), min(HZ, n - 1 - t), atr[t]; r = None
            if h > 0:
                r = _walk(*arr, atr, int(t), side, float(b["sl_atr"]), float(b["tp_atr"]), int(h), cost["slippage_spread_fraction"], cost["commission_usd_per_oz"]); entry = r[3]
            else: entry = arr[3][t] + (arr[4][t] if side > 0 else 0)
            is_open = r is None or (r[0] == 0 and h < HZ); free = n if is_open else t + r[2]
            hist.append({"utc": m.time_utc.iloc[t] + pd.Timedelta(minutes=5), "side": side, "entry": entry, "sl": entry - side * b["sl_atr"] * a, "tp": entry + side * b["tp_atr"] * a,
                         "res": "Abierta" if is_open else {1: "TP", -1: "SL", 2: "SL", 0: "Tiempo"}[r[0]], "pnl": None if is_open else r[1], "R": None if is_open else r[1] / (b["sl_atr"] * a), "model": KEYS[k].split(" (")[0]})
    hist = pd.DataFrame(hist, columns=["utc", "side", "entry", "sl", "tp", "res", "pnl", "R", "model"]).sort_values("utc", ascending=False, ignore_index=True)
    day = m.time.dt.normalize(); prev = m.close[day < day.iloc[-1]]
    return {"m": m, "x": x, "trend": rg.trend_regime, "vol": rg.vol_regime, "atr": float(x.atr14.iloc[-1]), "session": x.session.iloc[-1], "prev": float(prev.iloc[-1]) if len(prev) else float(m.open.iloc[0]), "sig": sig, "hist": hist}

def load_all():
    d = market(); c = d["candles"]; stamp = f"{c.iloc[-1, 0]}|{c.iloc[-1].get('time', '')}|{len(c)}|{float(c.close.iloc[-1])}"
    a = analyse(stamp, d["basis"], c)
    if CFG["record"] and d["state"] != "demo" and st.session_state.get("rec") != stamp:
        evaluate_completed_signals(a["m"])
        for k in KEYS: generate_signal(a["m"], k, models(), record=True)
        st.session_state["rec"] = stamp
    return d, a

def backtest_view(k, lo, hi):
    """Operaciones fuera de muestra en el rango y capital simulado con riesgo fijo por operacion."""
    t = trades(k); t = t[(t.time.dt.date >= lo) & (t.time.dt.date <= hi)].copy(); f = CFG["risk"] / 100; q = {"n": len(t)}
    if t.empty: return t, q
    t["cap"] = CFG["capital"] * (1 + f * t.R).cumprod(); eq = np.r_[CFG["capital"], t.cap]; w, l = t.R[t.R > 0].sum(), -t.R[t.R <= 0].sum()
    d = t.groupby(t.time.dt.normalize()).R.sum(); d = d.reindex(pd.bdate_range(lo, hi).union(d.index), fill_value=0.); dn = np.sqrt((np.minimum(d, 0) ** 2).mean())
    q |= {"ret": eq[-1] / eq[0] - 1, "wr": (t.R > 0).mean(), "pf": w / l if l else None, "dd": (eq / np.maximum.accumulate(eq) - 1).min(), "sharpe": d.mean() / d.std() * 252 ** .5 if len(d) > 1 and d.std() > 0 else None, "sortino": d.mean() / dn * 252 ** .5 if dn > 0 else None, "exp": t.R.mean(), "net": t.R.sum()}
    return t, q

# ------------------------------------------------------------------ piezas
def header(d, sub="Sistema Inteligente de Análisis Predictivo y Gestión de Riesgo Financiero"):
    txt, bg, fg = {"live": ("● Conectado", "#0b3a2a", GREEN), "closed": ("● Mercado cerrado", "#3a2f0b", YELLOW), "demo": ("● Demostración · datos históricos", "#3a2f0b", YELLOW)}[d["state"]]
    now = pd.Timestamp.now(TZ); mes = "Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split()[now.month - 1]
    H(f'<div class="top"><div><h1>Quantix FinTech</h1><div class="s">{sub}</div></div><div style="display:flex;gap:22px;align-items:center"><span class="pill" style="background:{bg};color:{fg}">{txt}</span><div style="text-align:center;font-size:13.5px">{now.day:02d} {mes} {now:%Y %H:%M:%S}<br><span style="color:#b5c0d8;font-size:12px">Bogotá (UTC-5)</span></div></div></div>')
    if d["state"] == "demo": H(f'<div class="warn">Sin precios en vivo: {html.escape(d["error"])} Se muestran velas reales de archivo, hasta el {d["candles"].iloc[-1, 0][:10]}.</div>')

def top_cards(d, a):
    ch = d["bid"] - a["prev"]; tr, tc = TREND[a["trend"]]; s1, s2 = SESSION[a["session"]]
    H(f'<div class="cards"><div class="card">{GOLD}<div><div style="font-size:21px;font-weight:700">XAUUSD</div><div class="m">Oro / USD · spread {d["ask"]-d["bid"]:.2f}</div></div><div class="px"><b>USD {d["bid"]:,.2f}</b><div style="color:{color(ch)};font-weight:600;font-size:14px">{"▲" if ch >= 0 else "▼"} {ch:+.2f} ({ch/a["prev"]*100:+.2f}%)</div></div></div>'
      f'<div class="card"><div class="ic">{svg(PULSE, BLUE)}</div><div><div class="l">Volatilidad (ATR 14)</div><div class="v">{a["atr"]:.2f}</div><div class="m">{VOL[a["vol"]]}</div></div></div>'
      f'<div class="card"><div class="ic">{svg(TRENDI, tc)}</div><div><div class="l">Régimen de Mercado</div><div class="v" style="color:{tc}">{tr}</div></div></div>'
      f'<div class="card"><div class="ic">{svg(GLOBE, BLUE)}</div><div><div class="l">Sesión Actual</div><div class="v" style="font-size:17px">{s1}</div><div class="m">{s2}</div></div></div></div>')

def price_chart(d, a, s, bars=60, h=385, extra=False):
    x = a["x"].tail(bars); t = x.time_utc.dt.tz_convert(TZ).dt.tz_localize(None); f = go.Figure()
    f.add_trace(go.Candlestick(x=t, open=x.open, high=x.high, low=x.low, close=x.close, name="Precio", increasing=dict(line_color=GREEN, fillcolor=GREEN), decreasing=dict(line_color=RED, fillcolor=RED)))
    for e, c in (("ema9", BLUE), ("ema21", YELLOW), ("ema50", PINK)): f.add_trace(go.Scatter(x=t, y=x[e], name=e.upper().replace("EMA", "EMA "), line=dict(color=c, width=1.8)))
    if extra:
        for c in ("bb_up", "bb_lo"): f.add_trace(go.Scatter(x=t, y=x[c], name="Bollinger", line=dict(color="#6f7fa3", width=1, dash="dot"), showlegend=c == "bb_up"))
    lv = [("", d["bid"], "#3b4a70")]
    if s["entry"]: lv += [("Entrada", s["entry"], "#1769e0"), ("TP", s["take_profit"], "#0f8f4a"), ("SL", s["stop_loss"], "#c22638")]
    for n, y, c in lv:
        f.add_hline(y=y, line=dict(color=c, width=1.3, dash="dash")); f.add_annotation(x=1, xref="paper", y=y, text=f"{y:,.2f}", showarrow=False, bgcolor=c, font=dict(color="#fff", size=11), xanchor="left", borderpad=3)
        if n: f.add_annotation(x=.86, xref="paper", y=y, text=f"<b>{n}: {y:,.2f}</b>", showarrow=False, bgcolor=c, font=dict(color="#fff", size=11), borderpad=4)
    full = pd.date_range(t.iloc[0], t.iloc[-1], freq="5min").difference(pd.DatetimeIndex(t)); f.update_xaxes(rangebreaks=[dict(values=list(full), dvalue=300000)] if len(full) else None)
    layout(f, h, xaxis_rangeslider_visible=False, legend=dict(x=0, y=1, bgcolor="rgba(5,10,24,.6)"), uirevision="k"); f.update_layout(margin=dict(l=8, r=70, t=8, b=8)); f.update_yaxes(side="right", tickformat=",.2f"); f.update_xaxes(tickformat="%H:%M"); return f

def signal_panel(a, s):
    title("◎ Señal Actual (IA)", s["model"]); side = s["signal"]; P = s["probabilities"]
    bg, tx = {"BUY": ("linear-gradient(180deg,#19b45c,#0c7a3b)", "▲ BUY (COMPRA)"), "SELL": ("linear-gradient(180deg,#e0394b,#99202e)", "▼ SELL (VENTA)"), "HOLD": ("linear-gradient(180deg,#3a4767,#28334f)", "HOLD (ESPERAR)")}[side]
    H(f'<div class="sig" style="background:{bg}">{tx}</div>'); p = s["probability"] if side != "HOLD" else max(P["BUY"], P["SELL"]); c = {"BUY": GREEN, "SELL": RED, "HOLD": MUTED}[side]; lado = side if side != "HOLD" else ("BUY" if P["BUY"] >= P["SELL"] else "SELL")
    ring = f'<svg width="38" height="38" viewBox="0 0 36 36"><circle cx="18" cy="18" r="14" fill="none" stroke="#17213c" stroke-width="4"/><circle cx="18" cy="18" r="14" fill="none" stroke="{c}" stroke-width="4" stroke-dasharray="{p*87.96:.1f} 88" transform="rotate(-90 18 18)"/></svg>'
    H(f'<div class="g" style="grid-template-columns:minmax(0,1.35fr) repeat(3,minmax(0,1fr));gap:6px"><div class="b"><div class="l">Prob. de TP ({lado})</div><div style="display:flex;gap:7px;justify-content:center;align-items:center">{ring}<span class="v" style="margin:0">{pct(p)}</span></div></div>' + box("Entrada", num(s["entry"])) + box("Stop Loss", num(s["stop_loss"]), RED if s["entry"] else MUTED) + box("Take Profit", num(s["take_profit"]), GREEN if s["entry"] else MUTED) + "</div>")
    H(grid([box("Riesgo (USD/oz)", num(s["sl_distance"])), box("Beneficio (USD/oz)", num(s["tp_distance"]), GREEN if s["entry"] else MUTED), box("R/R", num(s["risk_reward"]), GREEN if s["entry"] else MUTED)], 3))
    st_ = {"CANDIDATE": tag("VALIDADA", "#0b3a2a", GREEN), "EXPERIMENTAL": tag("EXPERIMENTAL", "#3a2f0b", YELLOW), "NO_TRADE": tag("SIN OPERACIÓN", "#28334f")}[s["status"]]
    just = s["justification"]
    for en, es in {"Bullish": "alcista", "Bearish": "bajista", "Ranging": "lateral", "volatilidad High": "volatilidad alta", "volatilidad Normal": "volatilidad normal", "volatilidad Low": "volatilidad baja", "sesión Overlap": "sesión Londres-Nueva York", "sesión London": "sesión Londres", "sesión NewYork": "sesión Nueva York"}.items(): just = just.replace(en, es)
    kv = [("Estado", st_), ("Estrategia Detectada", ", ".join(s["active_strategies"][:3]) or "Ninguna regla clásica" if side != "HOLD" else "—"), ("Régimen", TREND[a["trend"]][0]), ("BUY · HOLD · SELL", f'{pct(P["BUY"])} · {pct(P["HOLD"])} · {pct(P["SELL"])}'), ("Justificación", html.escape(just))]
    H('<div class="kv">' + "".join(f"<div><span>{k}</span><span>{v}</span></div>" for k, v in kv) + "</div>")

def model_table():
    M = metrics(); rows = []
    for k in KEYS:
        v = M["models"][k]; c, t = v["test"], v["test_trading"]; ok = v["policy"]["edge_validated"]
        rows.append([KEYS[k], num(c["accuracy"], 3), num(c["f1_macro"], 3), pct(t["win_rate"]), num(t["profit_factor"], 3), num(t["expectancy_R"], 3, True) + " R", tag("Validado", "#0b3a2a", GREEN) if ok else tag("Sin ventaja", "#3a2f0b", YELLOW)])
    H(table(["Modelo", "Accuracy", "F1 macro", "Win Rate", "Profit Factor", "Expectancy", "Estado"], rows, on=list(KEYS).index(CFG["model"])))

def metric_boxes(q):
    H(grid([box("Rentabilidad", pct(q.get("ret"), 2, True), color(q.get("ret"))), box("Win Rate", pct(q.get("wr"))), box("Profit Factor", num(q.get("pf"), 3))], 3) + grid([box("Max Drawdown", pct(q.get("dd"), 2), RED), box("Sharpe Ratio", num(q.get("sharpe")), color(q.get("sharpe"))), box("Sortino Ratio", num(q.get("sortino")), color(q.get("sortino")))], 3))
def sim_note(): return f'Simulación: {CFG["capital"]:,.0f} USD y riesgo del {CFG["risk"]:g} % por operación, neta de spread y slippage.'

def equity_chart(t, q, h=270):
    f = go.Figure(); c = GREEN if q["ret"] >= 0 else RED; lo = min(t.cap.min(), CFG["capital"]) * .995; f.add_trace(go.Scatter(x=t.time, y=np.full(len(t), lo), line=dict(width=0), hoverinfo="skip")); f.add_trace(go.Scatter(x=t.time, y=t.cap, fill="tonexty", fillcolor="rgba(22,224,122,.13)" if c == GREEN else "rgba(255,77,94,.13)", line=dict(color=c, width=2), name="Capital", hovertemplate="%{y:,.0f} USD")); f.add_hline(y=CFG["capital"], line=dict(color=MUTED, width=1, dash="dash"))
    f.add_annotation(x=1, y=1, xref="paper", yref="paper", text=f"<b>{pct(q['ret'], 2, True)}</b>", showarrow=False, bgcolor="#0f8f4a" if q["ret"] >= 0 else "#c22638", font=dict(color="#fff"), borderpad=5); layout(f, h, showlegend=False); f.update_yaxes(tickformat=",.0f"); return f

def signals_table(h, n=6):
    if h.empty: H('<div class="note">Ningún modelo superó sus filtros en las velas cargadas.</div>'); return
    R = {"Abierta": tag("Abierta", "#174ea6"), "TP": tag("✓ TP", "#0b5a33"), "SL": tag("✕ SL", "#8f1f2d"), "Tiempo": tag("Tiempo", "#28334f")}
    rows = [[len(h) - i, f"{r.utc.tz_convert(TZ):%d/%m %H:%M}", tag("BUY", "#0f8f4a") if r.side > 0 else tag("SELL", "#c22638"), num(r.entry), num(r.sl), num(r.tp), R[r.res], f'<span style="color:{color(r.pnl)}">{num(r.pnl, 2, True)}</span>', f'<span style="color:{color(r.R)}">{num(r.R, 2, True)}</span>', r.model] for i, r in enumerate(h.head(n).itertuples())]
    H(table(["#", "Fecha/Hora", "Señal", "Entrada", "SL", "TP", "Resultado", "USD/oz", "R", "Modelo"], rows))
HIST_NOTE = "Señales reconstruidas: cada modelo aplicado a las velas recientes, una operación a la vez y con costes. Son simuladas; no se enviaron órdenes."

# ------------------------------------------------------------------ barra lateral
PAGES = {"Panel Principal": "dashboard", "Análisis de Mercado": "candlestick_chart", "Predicción IA": "psychology", "Estrategias": "schema", "Comparación de Modelos": "compare", "Backtesting": "fact_check", "Gestión de Riesgo": "shield", "Historial de Señales": "history", "Configuración": "settings"}
page = st.session_state.setdefault("page", "Panel Principal")
def go_to(p): st.session_state["page"] = p
with st.sidebar:
    H('<div style="display:flex;gap:12px;align-items:center;margin:-.6rem 0 1rem"><svg width="50" height="50" viewBox="0 0 50 50"><defs><linearGradient id="g" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#6d35e8"/><stop offset="1" stop-color="#ff5fb0"/></linearGradient></defs><circle cx="25" cy="25" r="24" fill="#0d1430" stroke="#26324f"/><g fill="url(#g)"><rect x="11" y="28" width="6" height="10" rx="1"/><rect x="20" y="23" width="6" height="15" rx="1"/><rect x="29" y="18" width="6" height="20" rx="1"/></g><path d="M10 23l10-7 6 3 12-9m-7 0h7v7" stroke="url(#g)" stroke-width="3" fill="none"/></svg><div><div style="font-size:22px;font-weight:800;letter-spacing:.5px;line-height:1.1">QUANTIX</div><div style="font-size:16px;color:#c6d0e6">FinTech</div></div></div>')
    for p, ic in PAGES.items(): st.button(p, icon=f":material/{ic}:", key=f"nav_{ic}", type="primary" if p == page else "secondary", on_click=go_to, args=(p,), **_W)
    st.divider()
    st.selectbox("Instrumento", ["XAUUSD (Oro)"], disabled=True); st.selectbox("Temporalidad", ["M5"], disabled=True, help="Los modelos se entrenaron solo con velas M5.")
    CFG["model"] = st.selectbox("Modelo", list(KEYS), index=list(KEYS).index(CFG["model"]), format_func=KEYS.get)
    _t = trades("xgboost").time; A, B = _t.min().date(), _t.max().date(); r_ = st.date_input("Rango del backtesting", (A, B), min_value=A, max_value=B, format="YYYY-MM-DD"); LO, HI = r_ if len(r_) == 2 else (r_[0], B)
    with st.container(key="refresh"):
        if st.button("Actualizar Análisis", icon=":material/play_arrow:", key="go", **_W): analyse.clear()
    H(f'<div style="border-top:1px solid #18223c;padding-top:12px;margin-top:8px;font-size:13px"><span style="color:{GREEN}">●</span> Modelos cargados<div style="color:#93a1bd;font-size:12px">RF | XGBoost | MLP</div></div>')
models()
def live(fn): st.fragment(fn, run_every=f'{CFG["refresh"]}s')()

# ------------------------------------------------------------------ paginas
def page_home():
    d, a = load_all(); s = a["sig"][CFG["model"]]; header(d); top_cards(d, a); left, right = st.columns([2.3, 1], gap="small"); t, q = backtest_view(CFG["model"], LO, HI)
    with left:
        with card("chart"): title("Gráfico de Precio - XAUUSD (M5)", "hora de Bogotá"); plot(price_chart(d, a, s), "home_px")
        c1, c2 = st.columns([1.55, 1], gap="small")
        with c1, card("cmp"): title("Comparación de Modelos", "fuera de muestra, periodo completo"); model_table()
        with c2, card("met"): title("Métricas de Backtesting", KEYS[CFG["model"]]); metric_boxes(q)
    with right, card("sig"): signal_panel(a, s)
    c1, c2 = st.columns([1, 1.45], gap="small")
    with c1, card("eq"):
        title("Curva de Capital", f'backtesting · {KEYS[CFG["model"]]}')
        if q["n"]: plot(equity_chart(t, q, 215), "home_eq"); H(f'<div class="note">{sim_note()}</div>')
        else: H('<div class="note">Sin operaciones en el rango elegido.</div>')
    with c2, card("hist"): title("Historial de Señales Recientes", "tres modelos"); signals_table(a["hist"]); H(f'<div class="note">{HIST_NOTE}</div>')
    H('<div class="warn">Uso académico. En las pruebas históricas ningún modelo demostró ventaja estadística después de costes. No es asesoría financiera ni se envían órdenes.</div>')

def page_market():
    d, a = load_all(); header(d, "Análisis de mercado"); top_cards(d, a); x = a["x"].tail(150); t = x.time_utc.dt.tz_convert(TZ).dt.tz_localize(None)
    with card("m1"): title("XAUUSD (M5)", "150 velas, EMA y Bandas de Bollinger"); plot(price_chart(d, a, a["sig"][CFG["model"]], 150, 470, True), "mk_px")
    c1, c2 = st.columns(2, gap="small")
    with c1, card("m2"):
        title("RSI (14)", num(x.rsi14.iloc[-1], 1)); f = go.Figure(go.Scatter(x=t, y=x.rsi14, line=dict(color=PURPLE, width=2), name="RSI"))
        for v in (30, 70): f.add_hline(y=v, line=dict(color=MUTED, width=1, dash="dot"))
        plot(layout(f, 210).update_yaxes(range=[0, 100]), "mk_rsi")
    with c2, card("m3"):
        title("MACD (12, 26, 9)"); f = go.Figure(go.Bar(x=t, y=x.macd_hist, marker_color=np.where(x.macd_hist >= 0, GREEN, RED), name="Histograma")); f.add_trace(go.Scatter(x=t, y=x.macd, line=dict(color=BLUE), name="MACD")); f.add_trace(go.Scatter(x=t, y=x.macd_signal, line=dict(color=YELLOW), name="Señal")); plot(layout(f, 210, showlegend=False), "mk_macd")

def page_ai():
    d, a = load_all(); header(d, "Predicción de los tres modelos sobre la última vela cerrada"); cs = st.columns(3, gap="small")
    for c, (k, n) in zip(cs, KEYS.items()):
        with c, card(f"ai_{k}"): signal_panel(a, a["sig"][k])
    S = [a["sig"][k]["signal"] for k in KEYS]; top = max(("BUY", "SELL", "HOLD"), key=S.count); n = S.count(top)
    with card("cons"):
        title("Consenso del comité"); H(grid([box("Decisión mayoritaria", top if n > 1 else "Sin mayoría", {"BUY": GREEN, "SELL": RED}.get(top, "#fff") if n > 1 else YELLOW), box("Modelos de acuerdo", f"{n} de 3"), box("BUY / HOLD / SELL", f'{S.count("BUY")} / {S.count("HOLD")} / {S.count("SELL")}')], 3))
        H('<div class="note">Cada voto es la decisión final del modelo, con su umbral y sus filtros. El acuerdo entre modelos no se ha validado como señal operativa.</div>')

def page_strategies():
    d, a = load_all(); header(d, "Estrategias clásicas"); s = run_strategies(a["x"]).tail(100).reset_index(drop=True); t = a["x"].time_utc.tail(100).dt.tz_convert(TZ).reset_index(drop=True); rows = []
    for k in s:
        i = np.flatnonzero(s[k].to_numpy()); rows.append((i[-1] if len(i) else -1, [k, FAMILY[k], (tag("BUY", "#0f8f4a") if s[k][i[-1]] > 0 else tag("SELL", "#c22638")) if len(i) else "—", f"{t[i[-1]] + pd.Timedelta(minutes=5):%d/%m %H:%M}" if len(i) else "—", 99 - i[-1] if len(i) else "> 100"]))
    c1, c2 = st.columns(2, gap="small")
    with c1, card("s1"): title("Última activación", "últimas 100 velas"); H(table(["Estrategia", "Familia", "Señal", "Hora", "Velas atrás"], [r for _, r in sorted(rows, key=lambda q: -q[0])]))
    with c2, card("s2"):
        title("Resultado histórico", "expectancy neta en R, periodo de prueba"); z = report("strategy_comparison.csv")
        if len(z): z = z[z.periodo == "test"].sort_values("expectancy_R", ascending=False); H(table(["Estrategia", "Operaciones", "Win Rate", "Profit Factor", "Expectancy"], [[r.estrategia, int(r.trades), pct(r.win_rate), num(r.profit_factor, 3), f'<span style="color:{color(r.expectancy_R)}">{num(r.expectancy_R, 3, True)}</span>'] for r in z.itertuples()])); H('<div class="note">Ninguna de las 17 demostró ventaja estable entre periodos.</div>')

def page_models():
    header(market(), "Comparación de modelos fuera de muestra"); M = metrics()["models"]
    with card("c1"): title("Resultados en el periodo de prueba", "nov-2025 a dic-2026"); model_table()
    c1, c2 = st.columns(2, gap="small")
    with c1, card("c2"):
        title("Expectancy con intervalo del 95 %", "R por operación"); T = [M[k]["test_trading"] for k in KEYS]; e = [t["expectancy_R"] for t in T]
        f = go.Figure(go.Scatter(x=e, y=list(KEYS.values()), mode="markers", marker=dict(size=13, color=BLUE), error_x=dict(type="data", symmetric=False, array=[t["boot_hi"] - v for t, v in zip(T, e)], arrayminus=[v - t["boot_lo"] for t, v in zip(T, e)], color=BLUE, thickness=2.5))); f.add_vline(x=0, line=dict(color=YELLOW, dash="dash")); plot(layout(f, 270).update_xaxes(tickformat="+.2f"), "cm_e"); H('<div class="note">Para hablar de ventaja, el intervalo completo debería quedar a la derecha de cero.</div>')
    with c2, card("c3"):
        title("Calibración", "probabilidad estimada frente a observada"); f = go.Figure(go.Scatter(x=[.1, .5], y=[.1, .5], line=dict(color=MUTED, dash="dash"), name="Ideal"))
        for k, c in zip(KEYS, (GREEN, BLUE, PINK)): q = pd.DataFrame(M[k]["calibration_test"]); f.add_trace(go.Scatter(x=q.predicted, y=q.observed, name=KEYS[k], mode="lines+markers", line=dict(color=c)))
        layout(f, 270, legend=dict(x=0, y=1)); f.update_layout(hovermode="closest"); f.update_xaxes(tickformat=".0%"); f.update_yaxes(tickformat=".0%"); plot(f, "cm_c"); H('<div class="note">Cerca de la diagonal, el porcentaje mostrado es creíble. No implica que sea rentable.</div>')

def page_backtest():
    header(market(), "Backtesting fuera de muestra"); k = CFG["model"]; t, q = backtest_view(k, LO, HI); t1, t2, t3 = st.tabs(["Resultados", "Operaciones", "Walk Forward"])
    with t1:
        if not q["n"]: st.info("Sin operaciones en el rango elegido.")
        else:
            c1, c2 = st.columns([2, 1], gap="small")
            with c1, card("b1"): title("Curva de Capital", KEYS[k]); plot(equity_chart(t, q, 390), "bt_eq"); H(f'<div class="note">{sim_note()}</div>')
            with c2, card("b2"): title("Métricas", f"{LO} a {HI}"); metric_boxes(q); H(grid([box("Operaciones", f'{q["n"]:,}'), box("Expectancy", num(q["exp"], 3, True) + " R", color(q["exp"])), box("Resultado", num(q["net"], 1, True) + " R", color(q["net"]))], 3)); g = t.groupby("session").R.agg(["size", "mean"]); H(table(["Sesión", "Operaciones", "Expectancy (R)"], [[SESSION[i][0], int(r["size"]), num(r["mean"], 3, True)] for i, r in g.iterrows()]))
    with t2: st.dataframe(t.assign(side=t.side.map({1: "BUY", -1: "SELL"}), result=t.result.map({1: "TP", -1: "SL", 0: "Tiempo", 2: "Ambigua"})).rename(columns={"side": "Señal", "result": "Resultado", "entry": "Entrada", "exit": "Salida", "time": "Hora de servidor", "session": "Sesión"}).drop(columns=["cap", "ret_pct"], errors="ignore").round(3), hide_index=True, height=560, **_WP)
    with t3:
        w = report("walk_forward.csv")
        with card("b3"):
            title("Validación Walk Forward", "cinco bloques de 2022 a 2025")
            if len(w): f = go.Figure([go.Bar(x=[f"Bloque {b}" for b in z.bloque], y=z.expectancy_R, name=KEYS[m_], marker_color=c) for (m_, c) in zip(KEYS, (GREEN, BLUE, PINK)) for z in [w[w.modelo == m_]] if len(z)]); f.add_hline(y=0, line=dict(color="#fff", width=1)); plot(layout(f, 330, legend=dict(orientation="h", y=1.12)), "bt_wf"); H(table(["Bloque", "Desde", "Hasta", "Modelo", "Operaciones", "Win Rate", "Profit Factor", "Expectancy (R)"], [[r.bloque, r.desde, r.hasta, KEYS.get(r.modelo, r.modelo), r.trades, pct(r.win_rate), num(r.profit_factor, 3), num(r.expectancy_R, 3, True)] for r in w.itertuples()]))

def page_risk():
    d, a = load_all(); header(d, "Gestión de riesgo"); s = a["sig"][CFG["model"]]; b = load_production()["barriers"]; c1, c2 = st.columns([1, 1.6], gap="small")
    with c1, card("r1"):
        title("Calculadora de posición"); side = st.radio("Dirección", ["BUY", "SELL"], index=int(s["signal"] == "SELL"), horizontal=True); cap = st.number_input("Capital (USD)", 100, 10_000_000, int(CFG["capital"]), 500); rk = st.slider("Riesgo por operación (%)", .1, 3., float(CFG["risk"]), .1); lot = st.number_input("Onzas por lote", 1, 1000, 100, help="Supuesto habitual en XAUUSD. Compruébalo en la especificación del contrato de tu bróker.")
        z = 1 if side == "BUY" else -1; e = d["ask"] if z > 0 else d["bid"]; sl, tp = e - z * b["sl_atr"] * a["atr"], e + z * b["tp_atr"] * a["atr"]; u = calculate_risk(side, e, sl, tp, d["ask"] - d["bid"]); lots = np.floor(cap * rk / 100 / u["net_loss_if_sl"] / lot * 100) / 100
        H(grid([box("Entrada", num(e)), box("Stop Loss", num(sl), RED), box("Take Profit", num(tp), GREEN)], 3) + grid([box("Volumen máximo", f"{lots:.2f} lotes"), box("Pérdida si SL", num(-lots * lot * u["net_loss_if_sl"]), RED), box("Ganancia si TP", num(lots * lot * u["net_gain_if_tp"], 2, True), GREEN)], 3))
        H(f'<div class="note">SL a {b["sl_atr"]:g} ATR y TP a {b["tp_atr"]:g} ATR, con spread y slippage supuesto, sin comisión. El volumen se redondea hacia abajo.{" Con este capital no se alcanza el mínimo de 0,01 lotes." if lots < .01 else ""}</div>')
    with c2, card("r2"):
        t, q = backtest_view(CFG["model"], LO, HI); title("Drawdown histórico", KEYS[CFG["model"]])
        if q["n"]:
            eq = t.R.cumsum(); dd = eq - np.maximum(eq.cummax(), 0); run = (t.R <= 0).astype(int); run = run.groupby((run == 0).cumsum()).sum().max()
            H(grid([box("Drawdown máximo", num(dd.min(), 1) + " R", RED), box("Capital simulado", pct(q["dd"], 2), RED), box("Peor operación", num(t.R.min(), 2) + " R", RED), box("Racha perdedora", f"{int(run)} seguidas")], 4)); f = go.Figure(go.Scatter(x=t.time, y=dd, fill="tozeroy", line=dict(color=RED, width=2), name="Drawdown (R)")); plot(layout(f, 340), "rk_dd"); H('<div class="note">1 R = lo arriesgado en cada operación.</div>')

def page_history():
    d, a = load_all(); header(d, "Historial de señales"); t1, t2 = st.tabs(["Señales recientes", "Registro en vivo (paper trading)"]); h = a["hist"]
    with t1, card("h1"):
        z = h[h.R.notna()]; title("Señales recientes de los tres modelos"); H(grid([box("Señales", len(h)), box("Resueltas", len(z)), box("Win Rate", pct((z.R > 0).mean()) if len(z) else "—"), box("Resultado", num(z.R.sum(), 1, True) + " R", color(z.R.sum()))], 4)); signals_table(h, 60); H(f'<div class="note">{HIST_NOTE} Una muestra tan corta no permite evaluar a un modelo.</div>')
    with t2, card("h2"):
        title("Registro en vivo", "logs/signal_history.csv"); g = get_signal_history(); g = g[g.signal != "HOLD"]
        if g.empty: H(f'<div class="note">Sin señales registradas. El registro está {"activo" if CFG["record"] else "desactivado: actívalo en Configuración"}.</div>')
        else: st.dataframe(g.iloc[::-1][["timestamp", "model", "signal", "status", "entry", "stop_loss", "take_profit", "probability", "outcome", "pnl_R"]], hide_index=True, **_WP)

def page_config():
    header(market(), "Configuración"); t1, t2 = st.tabs(["Ajustes", "Documentación"])
    with t1, card("k1"):
        CFG["source"] = st.radio("Fuente de precios", ["Automática", "Demostración"], index=int(CFG["source"] != "Automática"), horizontal=True, help="Automática usa MetaTrader 5 y, si no está disponible, las velas de archivo.")
        c1, c2, c3 = st.columns(3); CFG["capital"] = c1.number_input("Capital simulado (USD)", 100, 10_000_000, int(CFG["capital"]), 1000); CFG["risk"] = c2.slider("Riesgo por operación (%)", .1, 3., float(CFG["risk"]), .1); o = [5, 10, 30, 60]; CFG["refresh"] = c3.selectbox("Actualizar cada (segundos)", o, index=o.index(CFG["refresh"]))
        CFG["record"] = st.toggle("Registrar señales en vivo (paper trading, sin órdenes)", CFG["record"], help="Guarda en logs/signal_history.csv las señales de cada vela nueva mientras el dashboard esté abierto."); H('<div class="note">Estos ajustes duran mientras la pestaña esté abierta. SL, TP, umbrales y modelos provienen del entrenamiento y no se cambian aquí.</div>')
    with t2:
        for n in ("README.md", "MODEL_CARD.md", "MODEL_COMPARISON.md", "DATA_DICTIONARY.md", "STRATEGY_RESEARCH.md", "TECHNICAL_ARCHITECTURE.md"):
            if (ROOT / n).exists():
                with st.expander(n): st.markdown((ROOT / n).read_text(encoding="utf-8"))

{"Panel Principal": lambda: live(page_home), "Análisis de Mercado": lambda: live(page_market), "Predicción IA": lambda: live(page_ai), "Estrategias": page_strategies, "Comparación de Modelos": page_models, "Backtesting": page_backtest, "Gestión de Riesgo": page_risk, "Historial de Señales": lambda: live(page_history), "Configuración": page_config}[page]()
