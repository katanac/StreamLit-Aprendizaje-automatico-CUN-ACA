"""Ejecutar desde la raiz del proyecto:  python -m pytest -q"""
import json
import shutil
import numpy as np
import pandas as pd
import pytest
from src.configuration import MODELS_DIR, load_production, raw_data_path
from src.data.loader import inventory
from src.features.feature_engineering import calculate_features, compute_indicators
from src.models.estimators import ProbabilityCalibrator
from src.signal_engine import signal_engine as eng
from src.signal_engine.policy import decide
from src.validation import simulator as sim
from src.validation.splits import chronological_split, walk_forward
from streamlit_integration import (MarketDataError, calculate_potential_profit, calculate_risk, evaluate_completed_signals,
                                   generate_signal, get_model_metrics, get_signal_history, predict_market, prepare_market_data)
from streamlit_integration.chart_data_service import chart_data
from streamlit_integration.signal_service import signal_from_candles


# ---------- integridad de datos
def test_source_unchanged():
    ref = pd.read_csv(MODELS_DIR.parent / "data/source_reference/inventory_sha256_initial.csv")
    if not raw_data_path().exists():
        pytest.skip("La fuente original no esta en este equipo")
    now = inventory(raw_data_path())
    assert list(now.file) == list(ref.file) and (now.sha256.values == ref.sha256.values).all()


def test_rejects_bad_input(candles):
    with pytest.raises(MarketDataError): prepare_market_data(candles.drop(columns="close"))
    with pytest.raises(MarketDataError): prepare_market_data(pd.DataFrame())
    b = candles.copy(); b.loc[5, "high"] = b.loc[5, "low"] - 1
    with pytest.raises(MarketDataError): prepare_market_data(b)
    b = candles.copy(); b.loc[5, "close"] = np.nan
    with pytest.raises(MarketDataError): prepare_market_data(b)


def test_does_not_mutate_input_and_optional_columns(candles, models):
    c = candles.copy(); prepare_market_data(c); pd.testing.assert_frame_equal(c, candles)
    m = prepare_market_data(candles.drop(columns=["spread", "tick_volume"]))
    assert m.spread_usd.gt(0).all()
    assert len(predict_market(m, None, models, last=1)) == 1


def test_time_conversion():
    b = dict(open=1., high=1., low=1., close=1.)
    m = prepare_market_data(pd.DataFrame([{"time": "2024-01-10 15:30", **b}, {"time": "2024-03-20 15:30", **b}, {"time": "2024-07-10 15:30", **b}]))
    assert list(m.time_ny.dt.strftime("%H:%M")) == ["08:30"] * 3
    assert list(m.time_utc.dt.strftime("%H:%M")) == ["13:30", "12:30", "12:30"]
    u = prepare_market_data(pd.DataFrame([{"time": "2024-07-10 12:30", **b}]), time_basis="utc")
    assert str(u.time[0]) == "2024-07-10 15:30:00"


def test_open_candle_is_dropped(candles):
    last = pd.to_datetime(candles.time_utc.iloc[-1])
    assert len(prepare_market_data(candles, drop_unclosed_after=last + pd.Timedelta(minutes=3))) == len(candles) - 1
    assert len(prepare_market_data(candles, drop_unclosed_after=last + pd.Timedelta(minutes=5))) == len(candles)


# ---------- indicadores y fuga de informacion
def test_indicators_against_reference(market):
    x = compute_indicators(market); c = market.close.to_numpy()
    e = c[0]
    for v in c[1:]: e += (v - e) * 2 / 22
    assert x.ema21.iloc[-1] == pytest.approx(e)
    assert x.bb_up.iloc[-1] == pytest.approx(c[-20:].mean() + 2 * c[-20:].std())
    assert x.rsi14.between(0, 100).all() and (x.atr14.iloc[1:] > 0).all()


def test_no_lookahead_in_features(market):
    full = calculate_features(market)
    for e in (1600, 1777, 1950):
        cut = calculate_features(market.iloc[:e])
        np.testing.assert_allclose(cut.iloc[-1], full.iloc[e - 1], atol=1e-9)
    alt = market.copy(); alt.loc[1801:, ["open", "high", "low", "close"]] *= 1.5       # futuro alterado
    np.testing.assert_allclose(calculate_features(alt).iloc[1600:1801], full.iloc[1600:1801], atol=1e-9)


def test_splits_are_chronological_and_purged():
    s = chronological_split(10000, gap=36)
    assert s["train"][-1] + 36 < s["validation"][0] and s["validation"][-1] + 36 < s["test"][0]
    for a, b in walk_forward(10000, 4, .4, 36): assert a[-1] + 36 < b[0]
    d = load_production()["split_dates"]
    assert d["train"]["hasta"] < d["validation"]["desde"] and d["validation"]["hasta"] < d["test"]["desde"]
    assert d["val_A"]["hasta"] < d["val_B"]["desde"]


# ---------- simulador y etiquetas
def toy(path, spread=0.0):
    p = np.array(path, float)
    return pd.DataFrame({"time": pd.date_range("2024-01-02 03:00", periods=len(p), freq="5min"), "open": p[:, 0], "high": p[:, 1],
                         "low": p[:, 2], "close": p[:, 3], "spread_usd": spread, "atr14": 1.0})


def test_barriers():
    flat = [100, 100.1, 99.9, 100]
    up = toy([flat, flat, [100, 102.5, 100, 102.4]] + [flat] * 5)
    assert sim.outcomes(up, 1, 1, 2, 4).result[0] == sim.TP and sim.outcomes(up, -1, 1, 2, 4).result[0] == sim.SL
    assert sim.triple_barrier_labels(up, 1, 2, 4).label[0] == 1
    both = toy([flat, [100, 102.5, 98.5, 100]] + [flat] * 5)
    assert sim.outcomes(both, 1, 1, 2, 4).result[0] == sim.AMBIGUOUS and sim.triple_barrier_labels(both, 1, 2, 4).label[0] == -1
    assert sim.triple_barrier_labels(toy([flat] * 8), 1, 2, 4).label.tolist()[:4] == [0] * 4
    gap = toy([flat, flat, [97, 97, 96, 97]] + [flat] * 5)
    assert sim.outcomes(gap, 1, 1, 2, 4).pnl[0] == pytest.approx(-3)        # el hueco se paga completo


def test_costs_reduce_pnl():
    flat = [100, 100.1, 99.9, 100]
    a, b = sim.outcomes(toy([flat] * 8), 1, 1, 2, 4).pnl[0], sim.outcomes(toy([flat] * 8, .2), 1, 1, 2, 4).pnl[0]
    assert a == pytest.approx(0) and b == pytest.approx(-.2 - 2 * .25 * .2)


# ---------- modelos
def test_models_load_and_feature_order(models, market):
    prod = load_production(); f = calculate_features(market)
    assert set(models) == {"random_forest", "xgboost", "mlp"}
    assert set(prod["features"]) <= set(f.columns)
    for m in models.values():
        a = m.predict_proba(f.tail(5)); b = m.predict_proba(f[f.columns[::-1]].tail(5))     # el orden de entrada no importa
        np.testing.assert_array_equal(a, b); np.testing.assert_allclose(a.sum(1), 1); assert (a >= 0).all()
        with pytest.raises(ValueError): m.predict_proba(f.drop(columns=prod["features"][0]))


def test_artifact_hash_is_enforced(tmp_path, monkeypatch):
    import src.models.model_loader as ml
    shutil.copytree(MODELS_DIR, tmp_path / "models"); (tmp_path / "models/mlp/model.joblib").write_bytes(b"x")
    monkeypatch.setattr(ml, "MODELS_DIR", tmp_path / "models")
    with pytest.raises(RuntimeError): ml.load_models()


def test_predictions(market, models):
    p = predict_market(market, "xgboost", models, last=50)
    assert len(p) == 50; np.testing.assert_allclose(p[["prob_hold", "prob_buy", "prob_sell"]].sum(axis=1), 1)
    with pytest.raises(MarketDataError): predict_market(market.tail(300), None, models)
    with pytest.raises(KeyError): predict_market(market, "lstm", models)


def test_calibrator_none_and_sum():
    r = np.random.default_rng(0); P = r.dirichlet([2, 1, 1], 500); y = np.array([r.choice(3, p=q) for q in P])
    for k in ("none", "sigmoid", "isotonic"): np.testing.assert_allclose(ProbabilityCalibrator(k).fit(P, y).transform(P).sum(1), 1)


# ---------- senales, SL/TP y riesgo
@pytest.mark.parametrize("side", ["BUY", "SELL", "HOLD"])
def test_signal_levels(market, models, monkeypatch, side):
    """Se fuerza la probabilidad para comprobar la geometria; no mide calidad predictiva."""
    P = {"BUY": [.1, .85, .05], "SELL": [.1, .05, .85], "HOLD": [.9, .05, .05]}[side]
    m = market.iloc[:market.index[(market.time.dt.hour == 12)][-1] + 1]
    monkeypatch.setattr(type(models["xgboost"]), "predict_proba", lambda self, f: np.tile(P, (len(f), 1)))
    s = generate_signal(m, "xgboost", models); json.dumps(s, allow_nan=False)
    assert s["signal"] == side
    if side == "HOLD":
        assert s["status"] == "NO_TRADE" and s["entry"] is None; return
    b, atr, k = load_production()["barriers"], compute_indicators(m).atr14.iloc[-1], 1 if side == "BUY" else -1
    assert s["status"] in ("CANDIDATE", "EXPERIMENTAL")
    assert k * (s["entry"] - s["stop_loss"]) == pytest.approx(b["sl_atr"] * atr, abs=.02)
    assert k * (s["take_profit"] - s["entry"]) == pytest.approx(b["tp_atr"] * atr, abs=.02)
    assert s["entry"] == pytest.approx(m.close.iloc[-1] + (m.spread_usd.iloc[-1] if side == "BUY" else 0), abs=.011)


def test_schedule_filter(market):
    x = compute_indicators(market); late = x[x.time.dt.hour == 23].tail(1)
    p = {"threshold": 0, "win_R": 2, "fail_R": .7, "max_spread_atr": 9}
    assert decide(np.array([[0, 1., 0]]), late, p, 12)[0][0] == 0


def test_risk():
    r = calculate_risk("BUY", 2650, 2647.5, 2655, .2)
    assert r["risk_reward"] == 2 and r["net_loss_if_sl"] == pytest.approx(2.6) and r["net_gain_if_tp"] == pytest.approx(4.95)
    q = calculate_potential_profit(.4, r); assert q["expectancy"] == pytest.approx(.4 * 4.95 - .6 * 2.6)
    assert calculate_potential_profit(q["breakeven_probability"], r)["expectancy"] == pytest.approx(0)
    assert calculate_risk("BUY", 2650, 2647.5, 2655, .2, 10)["net_loss_if_sl"] == pytest.approx(26)
    for bad in (("BUY", 2650, 2651, 2655, .2), ("SELL", 2650, 2647, 2655, .2), ("HOLD", 1, 1, 1, 0)):
        with pytest.raises(ValueError): calculate_risk(*bad)
    with pytest.raises(ValueError): calculate_potential_profit(1.2, r)


# ---------- paper trading e integracion
def test_paper_trading_lifecycle(tmp_path):
    f = tmp_path / "h.csv"; flat = [100, 100.1, 99.9, 100]; m = toy([flat] * 3 + [[100, 102.5, 100, 102]] + [flat] * 6)
    s = {"signal_id": "a", "server_time": str(m.time[0]), "signal": "BUY", "status": "EXPERIMENTAL", "entry": 100, "stop_loss": 99, "take_profit": 102}
    b = {"sl_atr": 1, "tp_atr": 2, "horizon": 4}
    assert eng.record_signal(s, 1.0, b, f) and not eng.record_signal(s, 1.0, b, f)
    assert evaluate_completed_signals(m.iloc[:1], f)["pending"] == 1
    assert evaluate_completed_signals(m.iloc[:3], f)["pending"] == 1
    r = evaluate_completed_signals(m.iloc[:4], f); assert r["pending"] == 0 and r["win_rate"] == 1 and r["net_R"] == pytest.approx(2)
    assert get_signal_history("TP", f).duration_bars[0] == 3


def test_services(candles, models, tmp_path, monkeypatch):
    monkeypatch.setattr(eng, "HISTORY_FILE", tmp_path / "h.csv")
    r = signal_from_candles(candles, None, models); json.dumps(r, allow_nan=False)
    assert len(get_signal_history()) == 1
    json.dumps(chart_data(candles, 100, r["signal"]), allow_nan=False)
    from streamlit_integration import metrics_service as ms
    assert len(ms.comparison_table()) == 3 and len(ms.strategy_table()) and len(ms.calibration_curve("mlp"))
    for k in models: assert "log_loss" in get_model_metrics(k)["test"]; ms.equity_curve(k)
