# Investigación de estrategias para XAUUSD M5

## Cómo leer este documento

- **Evidencia académica** no significa evidencia para XAUUSD M5: casi todos los estudios usan otros activos, periodos o costes.
- **Hipótesis**: no se localizó una investigación que respalde su rentabilidad. Se probó igualmente con nuestros datos.
- Las fuentes se consultaron por resumen o extracto, no por lectura completa. Antes de citarlas en el informe académico conviene revisar el texto original.

## Condiciones comunes

Señal al cierre; entrada en la apertura siguiente; una posición a la vez; **salida**: SL 2 ATR, TP 3 ATR o 24 velas (la misma para todas); spread histórico, slippage 0,25 × spread por ejecución a mercado, comisión 0. Periodos: entrenamiento (2020 a nov-2024), validación (nov-2024 a nov-2025) y prueba (nov-2025 a dic-2026). Detalle de Sharpe, Sortino, drawdown y promedios en `reports/strategy_comparison.csv`; por año y sesión, en la sección 8 del notebook.

## Resultados

Expectativa neta por operación, en R (pérdida planificada en el SL):

| Estrategia | Entrenamiento | Validación | Prueba | Operaciones en prueba | Win rate en prueba | Profit factor en prueba | t en prueba |
|---|---|---|---|---|---|---|---|
| NY Opening Range Breakout | -0.027 | -0.002 | -0.067 | 306 | 41,8 % | 0,87 | -1,14 |
| London-NY Momentum | -0.058 | +0.013 | +0.019 | 217 | 40,6 % | 1,03 | 0,23 |
| Impulse Reversal | -0.071 | -0.108 | -0.078 | 550 | 41,6 % | 0,86 | -1,69 |
| False Breakout | -0.096 | -0.050 | -0.012 | 1.263 | 42,8 % | 0,98 | -0,38 |
| Bollinger + RSI Reversion | -0.106 | -0.086 | -0.023 | 1.245 | 43,5 % | 0,96 | -0,75 |
| FVG Retest | -0.107 | -0.052 | +0.006 | 1.302 | 43,9 % | 1,01 | 0,20 |
| Azar (control) | -0.113 | -0.052 | -0.014 | 1.867 | 43,1 % | 0,97 | -0,56 |
| EMA Cross | -0.115 | -0.005 | +0.005 | 1.431 | 42,1 % | 1,01 | 0,17 |
| Trend Pullback | -0.116 | -0.040 | -0.045 | 1.703 | 41,6 % | 0,92 | -1,67 |
| Liquidity Sweep | -0.117 | -0.095 | -0.015 | 1.498 | 42,9 % | 0,97 | -0,54 |
| Momentum 1h | -0.118 | -0.075 | -0.012 | 2.293 | 41,9 % | 0,98 | -0,51 |
| ATR Breakout | -0.122 | +0.038 | +0.027 | 947 | 42,0 % | 1,05 | 0,71 |
| Asian Range Breakout | -0.127 | +0.105 | -0.031 | 125 | 43,2 % | 0,94 | -0,32 |
| Donchian Breakout | -0.127 | -0.025 | -0.024 | 2.053 | 41,3 % | 0,96 | -0,95 |
| Order Block Retest | -0.132 | -0.100 | -0.028 | 1.101 | 41,4 % | 0,95 | -0,83 |
| Break of Structure | -0.133 | -0.055 | -0.066 | 1.339 | 39,8 % | 0,88 | -2,18 |
| Change of Character | -0.135 | -0.074 | -0.049 | 1.572 | 40,5 % | 0,91 | -1,76 |
| Bollinger Squeeze | -0.164 | -0.060 | -0.098 | 1.208 | 37,7 % | 0,83 | -3,00 |

**Lectura.** Ninguna fue rentable en entrenamiento y ninguna alcanza t = 2 a favor en ningún periodo. Las que ganaron en validación (rango asiático, ATR Breakout, London-NY Momentum) venían de perder en entrenamiento, y la primera volvió a perder en prueba. Al probar 17 reglas, alguna saldrá positiva por azar. Las cifras son menos malas desde 2025 porque el spread pesa menos frente al ATR.

## Fichas

### A. Trend following

**EMA Cross**

- *Fundamento:* Diferencia de dos medias exponenciales como filtro paso bajo del precio.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* EMA 9 cruza EMA 21 a favor de la EMA 200.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* EMA 9, 21, 200.
- *Ventajas:* Simple; sigue tendencias largas. *Limitaciones:* Entra tarde; muchas señales falsas en rango. *Riesgo:* Rachas largas de pérdidas pequeñas.
- *Evidencia:* Mixta: un estudio de alta frecuencia halló reglas de medias rentables en oro con parámetros no tradicionales [1]; otros ven desaparecer el beneficio con costes [2][3].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento; en prueba positiva, sin significación estadística.

**Trend Pullback**

- *Fundamento:* Continuación tras retroceso dentro de una tendencia.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* EMA 21, 50 y 200 alineadas; el precio toca la EMA 21 y cierra a favor.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* EMA 9, 21, 50, 200.
- *Ventajas:* Mejor precio que comprar la ruptura. *Limitaciones:* No distingue retroceso de giro. *Riesgo:* Entrar al final de la tendencia.
- *Evidencia:* Hipótesis: sin evidencia específica localizada.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**Momentum 1h**

- *Fundamento:* Autocorrelación positiva de retornos: el signo pasado anticipa el futuro.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* El avance de 12 velas cruza 3 ATR.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* ROC, ATR.
- *Ventajas:* Regla objetiva. *Limitaciones:* Entra tras un movimiento ya extendido. *Riesgo:* Reversión inmediata.
- *Evidencia:* Indirecta: hay momentum intradía documentado, pero entre franjas horarias concretas [4][5][6].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

### B. Breakout

**Donchian Breakout**

- *Fundamento:* Superación del extremo de N velas.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Cierre fuera del rango de 48 velas.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Máximo y mínimo móviles.
- *Ventajas:* Captura movimientos grandes. *Limitaciones:* Alta tasa de falsas rupturas. *Riesgo:* Comprar en el extremo.
- *Evidencia:* Indirecta: los stops agrupados pueden propagar movimientos en divisas [7].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**NY Opening Range Breakout**

- *Fundamento:* Expansión tras la contracción inicial de la sesión.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Primer cierre fuera del rango 09:30-10:00 de Nueva York, hasta las 13:00.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Rango de apertura.
- *Ventajas:* Pocas operaciones; hora líquida. *Limitaciones:* Depende de la sesión elegida. *Riesgo:* Días de noticias con doble ruptura.
- *Evidencia:* Académica en otros activos: petróleo [8] y acciones con noticias [9]. Una réplica no académica en índices no halló ventaja neta [10].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**False Breakout**

- *Fundamento:* Fracaso de la ruptura y retorno al rango.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* El cierre vuelve al rango de 48 velas tras salir de él.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Donchian.
- *Ventajas:* SL cercano al extremo. *Limitaciones:* Contradice tendencias fuertes. *Riesgo:* Operar contra una ruptura real.
- *Evidencia:* Hipótesis.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

### C. Mean reversion

**Bollinger + RSI Reversion**

- *Fundamento:* Reversión a la media tras una desviación de 2 sigmas.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Reentra en la banda con RSI previo < 30 o > 70.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Bollinger 20/2, RSI 14.
- *Ventajas:* Alta frecuencia de señales. *Limitaciones:* Falla en tendencia. *Riesgo:* Pérdidas concentradas en tendencias.
- *Evidencia:* En futuros del CSI 300, el beneficio de reglas con medias, KDJ y Bollinger se eliminó con costes [2].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**Impulse Reversal**

- *Fundamento:* Sobrerreacción de corto plazo.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Distancia a EMA 50 > 4 ATR y vela contraria.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* EMA 50, ATR.
- *Ventajas:* Señal poco frecuente. *Limitaciones:* Atrapa cuchillos cayendo. *Riesgo:* Colas pesadas.
- *Evidencia:* Hipótesis.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

### D. Price action

**Break of Structure**

- *Fundamento:* Ruptura del último swing a favor de la estructura.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Cierre más allá del último swing confirmado.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Swings de 5 velas.
- *Ventajas:* Definición causal y reproducible. *Limitaciones:* El swing se conoce 5 velas tarde. *Riesgo:* Igual que las rupturas.
- *Evidencia:* Hipótesis; relación indirecta con soportes y resistencias [11].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**Change of Character**

- *Fundamento:* Primera ruptura contra la estructura previa.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Cierre más allá del swing opuesto.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Swings.
- *Ventajas:* Detecta giros temprano. *Limitaciones:* Muchos giros fallidos. *Riesgo:* Operar contra tendencia.
- *Evidencia:* Hipótesis.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**Liquidity Sweep**

- *Fundamento:* Ejecución de stops y rechazo del nivel.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* La vela supera el swing y cierra de vuelta.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Swings.
- *Ventajas:* Racional microestructural. *Limitaciones:* Sin libro de órdenes solo se infiere. *Riesgo:* Confundir barrido con ruptura.
- *Evidencia:* Indirecta: las órdenes stop y take-profit se agrupan en niveles visibles [7][11].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**FVG Retest**

- *Fundamento:* Desequilibrio de tres velas que el precio revisita.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Primer retorno a un hueco > 0,25 ATR en 12 velas.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Rango de 3 velas, ATR.
- *Ventajas:* Nivel objetivo. *Limitaciones:* Definición arbitraria. *Riesgo:* El hueco se rellena por completo.
- *Evidencia:* Hipótesis: término de uso divulgativo.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento; en prueba positiva, sin significación estadística.

**Order Block Retest**

- *Fundamento:* Zona de la última vela contraria antes de la ruptura.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Primer retorno a la zona en 36 velas.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Swings, velas.
- *Ventajas:* SL definido. *Limitaciones:* Subjetivo; aquí se usa una aproximación. *Riesgo:* Zona ya consumida.
- *Evidencia:* Hipótesis.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

### E. Volatilidad

**ATR Breakout**

- *Fundamento:* Agrupamiento de volatilidad: a un movimiento grande le siguen otros.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Cuerpo > 2 ATR.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* ATR 14.
- *Ventajas:* Actúa en momentos activos. *Limitaciones:* La volatilidad persiste, el signo no. *Riesgo:* Slippage alto.
- *Evidencia:* El agrupamiento se observa en nuestros datos (autocorrelación de \|r\| = 0,34); la rentabilidad es hipótesis.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento; en prueba positiva, sin significación estadística.

**Bollinger Squeeze**

- *Fundamento:* Contracción seguida de expansión.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Ancho < 50 % de su media y cierre fuera de la banda.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Bollinger.
- *Ventajas:* Anticipa expansión. *Limitaciones:* No anticipa la dirección. *Riesgo:* Doble ruptura; spread caro en calma.
- *Evidencia:* Hipótesis; principio relacionado con [8].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

### F. Sesiones

**Asian Range Breakout**

- *Fundamento:* Ruptura del rango nocturno al llegar la liquidez europea.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* Primer cierre fuera del rango asiático, 08:00-12:00 de Londres.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Rango de sesión.
- *Ventajas:* Una o dos operaciones al día. *Limitaciones:* Muestra pequeña. *Riesgo:* Falsa ruptura en la apertura.
- *Evidencia:* Hipótesis.
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento y en prueba.

**London-NY Momentum**

- *Fundamento:* Persistencia del movimiento del día.
- *Funcionamiento y entrada (BUY; SELL es simétrica):* A las 08:30 de Nueva York, a favor del avance diario si supera 2 ATR.
- *Salida:* común (SL 2 ATR, TP 3 ATR, 24 velas).
- *Indicadores:* Apertura diaria, ATR.
- *Ventajas:* Una operación al día. *Limitaciones:* Coincide con noticias. *Riesgo:* Volatilidad extrema.
- *Evidencia:* Indirecta: predictibilidad entre franjas en acciones [4], futuros [5] y ETF de petróleo, oro y plata [6].
- *Aplicabilidad a XAUUSD M5:* No aplicable como sistema autónomo: expectativa neta negativa en entrenamiento; en prueba positiva, sin significación estadística.

## Advertencias metodológicas de la literatura

- **Costes:** en divisas, la predictibilidad intradía encontrada sin costes resulta muy sensible a ellos [3]. En mercados bursátiles, el poder predictivo de muchas reglas se pierde con costes bajos [12].
- **Data snooping:** probar muchas reglas exige corregir por comparaciones múltiples [12].
- **Etiquetado y validación:** triple barrera, purga y embargo se toman de López de Prado (2018) [13].

## Fuentes

1. *Does technical analysis beat the market? Evidence from high frequency trading in gold and silver.* SSRN 2652637. http://ssrn.com/abstract=2652637
2. *Profitability of simple stationary technical trading rules with high-frequency data of Chinese Index Futures.* arXiv 1710.07470. https://arxiv.org/pdf/1710.07470
3. Neely y Weller. *Intraday Technical Trading in the Foreign Exchange Market.* Fed de San Luis, WP 1999-016. https://fraser.stlouisfed.org/files/docs/publications/frbsl_wp/1999-016.pdf
4. Gao, Han, Li y Zhou (2018). *Market intraday momentum.* Journal of Financial Economics 129(2), 394-414. https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:2:p:394-414
5. Estudio de momentum intradía en más de 60 futuros y su relación con la cobertura (2021). https://www3.nd.edu/~zda/intramom.pdf
6. Estudio con ETF de petróleo, oro y plata; coautora Yahua Xu. https://scite.ai/authors/yahua-xu-WG260O
7. Osler (2002). *Stop-loss orders and price cascades in currency markets.* Fed de Nueva York, SR 150. https://www.newyorkfed.org/research/staff_reports/sr150
8. Holmberg, Lönnbark y Lundström (2013). *Assessing the profitability of intraday opening range breakout strategies.* Finance Research Letters 10(1), 27-33. https://econpapers.repec.org/RePEc:eee:finlet:v:10:y:2013:i:1:p:27-33
9. Zarattini, Barbon y Aziz (2024). *A Profitable Day Trading Strategy For The U.S. Equity Market.* SSRN 4729284. https://ssrn.com/abstract=4729284
10. Réplica publicada en un blog de MQL5 (no académica). https://www.mql5.com/en/blogs/post/776235
11. Osler. *Currency Orders and Exchange-Rate Dynamics: Explaining the Success of Technical Analysis.* Fed de Nueva York, SR 125. https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr125.pdf
12. Estudio de reglas técnicas en mercados desarrollados y emergentes con control de data snooping (2023). https://link.springer.com/10.1007/s11408-023-00433-2
13. López de Prado, M. (2018). *Advances in Financial Machine Learning.* Wiley, caps. 3 y 7.
