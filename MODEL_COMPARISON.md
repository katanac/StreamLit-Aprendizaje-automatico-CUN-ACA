# Comparación de modelos

Mismo problema, 61 variables, particiones, semilla y simulador. Cifras completas en `reports/metrics.json`, `walk_forward.csv` y `oos_trading.csv`.

## 1. Hiperparámetros elegidos (walk-forward interno, 3 bloques)

| Modelo | Configuración | Mejora media de log-loss |
|---|---|---|
| Random Forest | 300 árboles, profundidad 12, 100 muestras por hoja, 30 % de variables | 3,86 % |
| XGBoost | 300 árboles, profundidad 4, tasa 0,03, peso mínimo 200, L2 20 | 3,81 % |
| MLP | capas 32 y 16, ReLU, softmax, Adam 0,001, batch 512, L2 1,0, parada temprana (epoch 22) | 2,67 % |

## 2. Validación temporal (5 bloques, 2022-2025)

| Modelo | Mejora media | Peor bloque | Expectativa media (R) | Bloques positivos |
|---|---|---|---|---|
| Random Forest | 3,58 % | 2,76 % | −0,073 | 1 de 5 |
| **XGBoost** | **3,61 %** | **2,95 %** | −0,086 | 1 de 5 |
| MLP | 2,83 % | 1,98 % | −0,087 | 0 de 5 |

## 3. Validación B: umbral y selección

| Modelo | Umbral | Operaciones | Expectativa (R) | t | Rango medio | Ventaja validada |
|---|---|---|---|---|---|---|
| Random Forest | 30,2 % | 2.130 | −0,024 | −0,96 | 1,75 | no |
| **XGBoost** | 36,8 % | 873 | −0,004 | −0,10 | **1,25** | no |
| MLP | 35,1 % | 1.154 | −0,018 | −0,51 | 3,00 | no |

XGBoost se eligió aquí, **antes** de abrir la prueba.

## 4. Prueba (26-nov-2025 a 10-dic-2026)

| Métrica | Random Forest | XGBoost | MLP |
|---|---|---|---|
| Accuracy | 0,464 | 0,464 | 0,455 |
| Precision / Recall macro | 0,406 / 0,385 | 0,411 / 0,382 | 0,400 / 0,380 |
| F1 macro | 0,354 | 0,342 | 0,339 |
| ROC-AUC (OvR) | 0,606 | 0,609 | 0,600 |
| PR-AUC BUY (base 0,258) | 0,307 | 0,308 | 0,306 |
| PR-AUC SELL (base 0,295) | 0,358 | 0,366 | 0,353 |
| Brier (base 0,646) | 0,627 | 0,625 | 0,628 |
| Log-loss (base 1,069) | 1,046 | 1,040 | 1,045 |
| Win rate | 40,6 % | 40,8 % | 40,2 % |
| Profit factor | 0,940 | 0,997 | 0,939 |
| Expectativa (R) | −0,034 | −0,002 | −0,036 |
| Resultado neto (R) | −136 | −2 | −81 |
| Drawdown máximo (R) | 183 | 35 | 109 |
| Sharpe / Sortino | −1,71 / −2,29 | −0,05 / −0,07 | −1,41 / −1,88 |

| Expectativa por lado (R) | Random Forest | XGBoost | MLP |
|---|---|---|---|
| BUY | −0,052 (2.896 op.) | −0,052 (873) | −0,062 (1.762) |
| SELL | +0,014 (1.077) | +0,085 (510), IC [−0,014; +0,187] | +0,057 (498) |

La ventaja de SELL no es estadísticamente significativa y coincide con un periodo de caída.

## 5. Tres medidas que no deben confundirse (XGBoost)

| Medida | Valor | Pregunta que responde |
|---|---|---|
| Probabilidad estimada de la señal | 38,5 % de media; ocurrió el 37,9 % | ¿qué tan probable es que *esta* señal toque el TP? |
| Accuracy | 46,4 % | ¿cuántas velas clasifica bien entre tres clases? |
| Win rate fuera de muestra | 40,8 % | ¿cuántas operaciones cerraron con ganancia? |

## Conclusión
XGBoost es el más consistente y queda en equilibrio. Ninguno demuestra expectativa positiva neta.
