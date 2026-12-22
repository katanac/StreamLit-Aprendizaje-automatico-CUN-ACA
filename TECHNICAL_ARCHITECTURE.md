# Arquitectura técnica

```
CSV Vantage (solo lectura, SHA256)          Velas nuevas (Streamlit)
            \                                      /
             prepare_market_data  ->  compute_indicators  ->  calculate_features
                                          |                        |
                                 strategy_engine            modelo + calibrador
                                 (descripción)                     |
                                          \                 policy.decide (umbral, expectativa, horario, spread)
                                           \                       |
                                            signal_engine  <-  risk_engine
                                                   |
                                   JSON  +  historial de paper trading
```

| Módulo | Responsabilidad |
|---|---|
| `src/configuration.py` | `config.yaml` y `models/production/production.json` |
| `src/data/loader.py` | lectura, inventario y hashes |
| `src/preprocessing/cleaning.py` | contrato de entrada, conversión horaria, spreads faltantes |
| `src/features/feature_engineering.py` | indicadores, estructura, regímenes y variables |
| `src/strategies/strategy_engine.py` | 17 estrategias en seis familias |
| `src/validation/simulator.py` | triple barrera, backtest y métricas |
| `src/validation/splits.py` | particiones con purga y embargo |
| `src/models/estimators.py` | `ChronoMLP`, `ProbabilityCalibrator` |
| `src/models/model_loader.py`, `model_metrics.py` | carga verificada y métricas |
| `src/inference/prediction_engine.py` | `predict_market` |
| `src/signal_engine/policy.py`, `signal_engine.py` | decisión, señal y paper trading |
| `src/risk_engine/risk_engine.py` | riesgo, costes y expectativa |

## Decisiones de diseño

1. **Un solo código para investigar y producir.** Variables, simulador y política son las mismas funciones en notebook, pruebas y motor.
2. **Etiqueta = operación ejecutable.** Entrada en la apertura siguiente; BUY compra a ASK y sale a BID, SELL al revés; los huecos se pagan al precio de apertura.
3. **Hora.** El rótulo `+00:00` de la fuente es hora de servidor = Nueva York + 7 h. Londres y Nueva York se calculan con sus zonas reales, incluido el horario de verano.
4. **Sin fugas.** Swings confirmados 5 velas después; purga de 24 velas y embargo de 12; escalado, selección de variables, calibración y umbral sin la prueba; parada temprana cronológica en la MLP.
5. **Submuestreo de 1 de cada 3 velas** para ajustar: las etiquetas contiguas se solapan y son casi copias. La evaluación usa todas las velas.
6. **Normalización por ATR**, para que 2020 y 2026 sean comparables.
7. **Puerta de calidad `edge_validated`.** Exige t ≥ 2 en validación B y 4 de 5 bloques walk-forward positivos. Si falla, la señal es `EXPERIMENTAL`.
8. **scikit-learn para la MLP**: suficiente para una red de este tamaño y evita que Streamlit instale un framework pesado.

## Cálculo de la señal
BUY: entrada = cierre + spread; SELL: entrada = cierre. SL = entrada ∓ 2 ATR; TP = entrada ± 3 ATR. Se emite si la probabilidad supera el umbral, la expectativa estimada es positiva, la operación cabe antes del cierre diario y el spread no supera el percentil 95 de entrenamiento (en ATR).

`Expectancy = p × ganancia neta − (1 − p) × pérdida neta`. Se entregan dos versiones: con la pérdida media histórica cuando no se toca el TP (0,65 R) y el peor caso (todo fracaso pierde el SL completo).

## Seguridad
Los archivos joblib ejecutan código al abrirse: el cargador compara antes su SHA256 con `production.json`. Eso detecta daños o cambios accidentales; no sustituye obtener el proyecto de una fuente confiable.
