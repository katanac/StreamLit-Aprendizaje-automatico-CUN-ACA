# QUANTIX FINTECH · Motor de IA para XAUUSD M5

Proyecto integrador ACA 1, Aprendizaje Automático y Redes Neuronales (CUN). Motor independiente que estima la probabilidad de BUY, SELL y HOLD, propone SL y TP, calcula riesgo y se abstiene cuando no hay condiciones. **No envía órdenes.**

## Lo que hay que saber antes de usarlo

**Ningún modelo demostró rentabilidad neta.** En un año de prueba, el modelo elegido (XGBoost) quedó en equilibrio: 1.383 operaciones, win rate 40,8 %, profit factor 0,997, expectativa −0,002 R (IC 95 %: −0,061 a +0,059). Las probabilidades sí están bien calibradas. Por eso toda señal BUY/SELL sale con `status = "EXPERIMENTAL"`, y **la interfaz debe mostrarlo**.

## Instalación (Windows, Python 3.12 o 3.13)

```bat
cd "C:\Proyectos IA\QUANTIX_FINTECH"
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python streamlit_integration\integration_example.py
python -m pytest -q
```

La primera ejecución tarda unos segundos más porque Numba compila.

**Reentrenar:** abrir `notebooks/QUANTIX_FINTECH_ML_MASTER.ipynb` con el kernel de `.venv` y ejecutar todo (unos 8 min en 2 núcleos). Lee la fuente desde `config.yaml` (`data.raw_path`) en solo lectura y **reemplaza** los modelos y reportes. En otro equipo, definir la variable `QUANTIX_RAW_PATH`.

## Guía para el equipo Streamlit

Colocar `app.py` en la raíz del proyecto.

```python
import pandas as pd, streamlit as st
from streamlit_integration import MarketDataError, load_models
from streamlit_integration.signal_service import signal_from_candles
from streamlit_integration.chart_data_service import chart_data
from streamlit_integration.metrics_service import comparison_table, equity_curve

models = st.cache_resource(load_models)()          # cargar una sola vez
candles = pd.read_csv("data/processed/demo_candles_m5.csv")
try:
    r = signal_from_candles(candles, models=models, record=True)
except MarketDataError as e:
    st.error(str(e)); st.stop()
s = r["signal"]
st.metric(s["signal"], s["status"]); st.write(s["justification"])
chart = chart_data(candles, bars=300, signal=s)    # velas, indicadores, niveles y marcadores
```

### Entrada: DataFrame de velas M5

| Columna | Tipo | Obligatoria | Nota |
|---|---|---|---|
| `time` (o `timestamp`, `time_utc`, `datetime`) | fecha, texto ISO o epoch en segundos | sí | hora de **apertura** de la vela |
| `open`, `high`, `low`, `close` | número | sí | precios BID |
| `spread` | número, en puntos (18 = 0,18 USD) | recomendada | si falta se asume 18 y la señal pierde precisión |
| `tick_volume` | número | recomendada | si falta se usa un valor neutro |

- **Mínimo 1.500 velas**, contiguas y cerradas (unos 6 días hábiles).
- **Hora:** por defecto se asume hora de servidor MT5 de Vantage, aunque el rótulo diga `+00:00`. Si las velas están en UTC real, pasar `time_basis="utc"`. Equivocarse aquí desplaza las sesiones y altera las predicciones.
- Si la última vela puede estar abierta, pasar `now=<hora actual en la misma base>`.

### Funciones públicas (`from streamlit_integration import ...`)

| Función | Devuelve |
|---|---|
| `load_models(names=None)` | dict de modelos; verifica SHA256 |
| `prepare_market_data(df, time_basis="server", drop_unclosed_after=None)` | velas validadas |
| `calculate_features(market)` | matriz de variables |
| `predict_market(market, model=None, models=None, last=None)` | `prob_hold`, `prob_buy`, `prob_sell` y regímenes por vela |
| `generate_signal(market, model=None, models=None, exposure_oz=1.0, record=False)` | dict de la última vela |
| `calculate_risk(side, entry, stop_loss, take_profit, spread_usd, exposure_oz=1.0)` | riesgo y beneficio, brutos y netos |
| `calculate_potential_profit(probability, risk, avg_loss_fraction=1.0)` | expectativa y punto de equilibrio |
| `get_model_metrics(model=None)` | métricas de validación y prueba |
| `get_signal_history(status=None)` | historial de paper trading |
| `evaluate_completed_signals(market)` | resuelve pendientes y resume |

`model`: `"random_forest"`, `"xgboost"`, `"mlp"` o `None` (el seleccionado).

### Respuesta de `generate_signal`

Incluye los campos del contrato (`symbol`, `timeframe`, `timestamp`, `signal`, `entry`, `stop_loss`, `take_profit`, `probability`, `risk_reward`, `strategy`, `model`, `regime`, `status`) y además `signal_id`, `reference_price`, `sl_distance`, `tp_distance`, `probability_failure`, `probabilities`, `active_strategies`, `risk`, `potential`, `filters` y `justification`. Es serializable a JSON.

| `status` | Significado |
|---|---|
| `NO_TRADE` | abstención: `signal = "HOLD"`, niveles y `probability` en `null` |
| `EXPERIMENTAL` | supera los filtros, pero la política no demostró ventaja neta (situación actual) |
| `CANDIDATE` | supera los filtros y la política fue validada (hoy no ocurre) |

HOLD es lo más frecuente. Para ver BUY y SELL en pantalla, recorrer ventanas anteriores de las velas; no conviene simular señales.

**Al mostrar resultados**, no confundir: `probability` (éxito estimado de *esta* señal), `accuracy` (aciertos de clase del modelo) y `win_rate` (operaciones pasadas con ganancia).

### Errores
`MarketDataError`: datos inválidos o insuficientes · `KeyError`: modelo inexistente · `ValueError`: parámetros de riesgo incoherentes · `FileNotFoundError` / `RuntimeError`: artefacto ausente o alterado.

El historial se guarda en `logs/signal_history.csv`, pensado para un solo proceso. En Streamlit Cloud ese disco no es permanente: usar una base de datos.

## Supuestos por verificar
Comisión 0 y slippage de 0,25 × spread por ejecución a mercado (`config.yaml`). El motor informa por **1 onza**; `exposure_oz` permite escalar. Si se cambian los costes hay que reentrenar para que los umbrales sean coherentes.

## Estructura
`src/` motor · `streamlit_integration/` servicios · `models/` modelos y calibradores · `notebooks/` proceso completo · `reports/` métricas y gráficos · `tests/` pruebas · `documentation/` bitácora.

*Simulación académica. No es asesoría financiera ni garantiza resultados.*
