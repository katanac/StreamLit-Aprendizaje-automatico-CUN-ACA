# Model Card · QUANTIX XAUUSD M5

| | |
|---|---|
| **Modelos** | Random Forest, XGBoost (seleccionado), MLP 32-16 |
| **Tarea** | Tres clases: BUY, SELL, HOLD (triple barrera: SL 2 ATR, TP 3 ATR, 24 velas) |
| **Entrada** | 61 variables causales de velas M5 cerradas |
| **Salida** | Probabilidades calibradas (Platt en XGBoost y MLP, isotónica en Random Forest) |
| **Entrenamiento** | 2020-01-09 a 2024-11-12, 104.457 filas (1 de cada 3 velas) |
| **Validación A / B** | 2024-11-12 a 2025-05-22 (calibración) / 2025-05-22 a 2025-11-26 (umbral y selección) |
| **Prueba** | 2025-11-26 a 2026-12-10, usada una vez |

## Uso previsto
Demostración académica, apoyo al análisis, estimación de probabilidad y volatilidad, paper trading.

## Usos no previstos
Operar con dinero real, prometer rentabilidad, otros instrumentos, brókers o temporalidades.

## Resultados en prueba

| | Random Forest | XGBoost | MLP |
|---|---|---|---|
| Accuracy (base: 44,8 %) | 46,4 % | 46,4 % | 45,5 % |
| Mejora de log-loss frente a la base | 2,20 % | **2,75 %** | 2,32 % |
| AUC de dirección (azar = 0,5) | 0,518 | 0,513 | 0,518 |
| Operaciones | 3.973 | 1.383 | 2.260 |
| Win rate | 40,6 % | 40,8 % | 40,2 % |
| Profit factor | 0,940 | **0,997** | 0,939 |
| Expectativa neta (R) | −0,034 | **−0,002** | −0,036 |
| IC 95 % (bootstrap semanal) | [−0,069; +0,002] | [−0,061; +0,059] | [−0,086; +0,013] |

R = pérdida planificada en el SL.

## Interpretación
Los modelos predicen **cuándo** es probable un movimiento amplio, no **hacia dónde**. Las variables dominantes son la hora y la volatilidad. `edge_validated` es `false` en los tres.

## Limitaciones
- Un spread por vela: puede subestimar el coste real. Comisión y slippage son supuestos.
- Si SL y TP caen en la misma vela, el orden se desconoce: se excluye del entrenamiento y cuenta como pérdida en el backtest.
- No incluye noticias, calendario económico ni otras temporalidades. No modela swap.
- La probabilidad de BUY es la de tocar el TP antes que el SL en 24 velas; `1 − p` reúne SL y salidas por tiempo, algunas con ganancia.
- El mercado cambia: el oro pasó de 1.500 a más de 5.500 USD en la muestra.

## Mantenimiento
Vigilar calibración y expectativa en paper trading. Reentrenar con el notebook y reservar siempre un tramo posterior nuevo: **el conjunto de prueba actual ya fue visto** y no sirve para elegir una versión futura.
