# Diccionario de datos

## 1. Fuente Vantage (solo lectura)

84 CSV mensuales, 491.839 velas, 2020-01-02 01:00 a 2026-12-10 03:10 (hora de servidor).

| Columna | Tipo | Descripción | Observación |
|---|---|---|---|
| `open`, `high`, `low`, `close` | decimal | precio BID, USD por onza | sin nulos ni incoherencias |
| `tick_volume` | entero | cambios de precio en la vela; no es volumen negociado | 12 velas con 0 |
| `spread` | entero | puntos; 1 punto = 0,01 USD (deducido) | 818 velas con 0, tratadas como faltantes |
| `real_volume` | entero | volumen real | **siempre 0; no se usa** |
| `time_utc` | texto | apertura de la vela | rotulada `+00:00`, pero es **hora de servidor = Nueva York + 7 h** |

## 2. Datos preparados (`prepare_market_data`)

| Columna | Descripción |
|---|---|
| `time` | hora de servidor, sin zona |
| `time_utc` | UTC real |
| `time_ny` | hora local de Nueva York |
| `spread_usd` | spread en USD por onza |
| `spread_imputed` | verdadero si el spread era 0 o faltaba (mediana de las 288 velas previas) |

## 3. Variables predictivas

68 calculadas, 61 usadas por los modelos. Todas usan solo velas cerradas. *Sesiones:* Londres 08-17 h y Nueva York 08-17 h, en su hora local; Overlap es la coincidencia y Asia el resto.

| Variable | Descripción | En los modelos |
|---|---|---|
| `dist_ema9` | (cierre − EMA n) / ATR | sí |
| `dist_ema21` | (cierre − EMA n) / ATR | sí |
| `dist_ema50` | (cierre − EMA n) / ATR | sí |
| `dist_ema100` | (cierre − EMA n) / ATR | sí |
| `dist_ema200` | (cierre − EMA n) / ATR | sí |
| `slope_ema9` | cambio de la EMA n en 3, 6, 12 o 48 velas (n = 9, 21, 50, 200) / ATR | sí |
| `slope_ema21` | cambio de la EMA n en 3, 6, 12 o 48 velas (n = 9, 21, 50, 200) / ATR | sí |
| `slope_ema50` | cambio de la EMA n en 3, 6, 12 o 48 velas (n = 9, 21, 50, 200) / ATR | sí |
| `slope_ema200` | cambio de la EMA n en 3, 6, 12 o 48 velas (n = 9, 21, 50, 200) / ATR | sí |
| `ema9_21` | diferencia entre dos EMA / ATR | no (redundante) |
| `ema21_50` | diferencia entre dos EMA / ATR | no (redundante) |
| `ema50_200` | diferencia entre dos EMA / ATR | no (redundante) |
| `rsi14` | RSI de Wilder, 14 velas | no (redundante) |
| `macd_atr` | MACD (12, 26) / ATR | sí |
| `macd_hist_atr` | histograma MACD (señal 9) / ATR | sí |
| `mom_1` | avance del cierre en n velas / ATR | sí |
| `mom_3` | avance del cierre en n velas / ATR | sí |
| `mom_6` | avance del cierre en n velas / ATR | sí |
| `mom_12` | avance del cierre en n velas / ATR | sí |
| `mom_24` | avance del cierre en n velas / ATR | sí |
| `mom_48` | avance del cierre en n velas / ATR | sí |
| `mom_288` | avance del cierre en n velas / ATR | sí |
| `roc_12` | variación porcentual en 12 velas | no (redundante) |
| `atr_pct` | ATR 14 como % del precio | sí |
| `atr_pctile` | percentil del ATR relativo en 1.000 velas | sí |
| `bb_pos` | posición en las bandas (±1 = banda) | no (redundante) |
| `bb_width_atr` | ancho de bandas / ATR | sí |
| `bb_width_rel` | desviación de 20 velas frente a su media de 288 | sí |
| `range_atr` | rango de la vela / ATR | sí |
| `tr_ratio` | rango verdadero medio de 6 velas / 48 velas | sí |
| `ret_std_48` | desviación de retornos, 48 velas (pb) | sí |
| `dist_swing_high` | distancia al último máximo confirmado (resistencia) / ATR | sí |
| `dist_swing_low` | distancia al último mínimo confirmado (soporte) / ATR | sí |
| `hh` | signo: último máximo frente al anterior | sí |
| `ll` | signo: último mínimo frente al anterior | sí |
| `structure_trend` | dirección de la última ruptura de estructura | sí |
| `bos_sum12` | suma con signo de eventos en 12 velas: BOS | sí |
| `bos_since` | velas desde el último evento (máx. 288): BOS | sí |
| `choch_sum12` | suma con signo de eventos en 12 velas: CHOCH | sí |
| `choch_since` | velas desde el último evento (máx. 288): CHOCH | sí |
| `sweep_sum12` | suma con signo de eventos en 12 velas: SWEEP | sí |
| `sweep_since` | velas desde el último evento (máx. 288): SWEEP | sí |
| `fvg_sum12` | suma con signo de eventos en 12 velas: FVG | sí |
| `fvg_since` | velas desde el último evento (máx. 288): FVG | sí |
| `dist_don_hi` | distancia al máximo de 48 velas / ATR | sí |
| `dist_don_lo` | distancia al mínimo de 48 velas / ATR | sí |
| `dist_asia_hi` | cierre frente al máximo asiático del día / ATR | sí |
| `dist_asia_lo` | cierre frente al mínimo asiático del día / ATR | sí |
| `dist_day_open` | cierre frente a la apertura del día / ATR | sí |
| `body_atr` | cuerpo con signo / ATR | no (redundante) |
| `body_ratio` | cuerpo / rango | sí |
| `upper_wick` | mecha superior / rango | sí |
| `lower_wick` | mecha inferior / rango | sí |
| `engulfing` | envolvente (+1 alcista, −1 bajista) | sí |
| `doji` | cuerpo ≤ 10 % del rango | sí |
| `pin_bar` | mecha ≥ 60 % y cuerpo ≤ 30 % (+1 inferior, −1 superior) | sí |
| `hammer` | pin bar inferior tras caída de 5 velas | sí |
| `shooting_star` | pin bar superior tras subida de 5 velas | sí |
| `hour_sin` | hora de Nueva York codificada en círculo | sí |
| `hour_cos` | hora de Nueva York codificada en círculo | sí |
| `dow` | día de la semana (0 = lunes) | sí |
| `sess_asia` | 1 si la vela pertenece a la sesión | sí |
| `sess_london` | 1 si la vela pertenece a la sesión | sí |
| `sess_overlap` | 1 si la vela pertenece a la sesión | sí |
| `sess_newyork` | 1 si la vela pertenece a la sesión | sí |
| `trend_regime` | +1 alcista, −1 bajista, 0 lateral | sí |
| `vol_rel` | log de ticks frente a su media de 288 velas | sí |
| `spread_atr` | spread / ATR | sí |

## 4. Etiqueta

| Código | Clase | Definición |
|---|---|---|
| 0 | HOLD | ninguna dirección alcanza TP antes que SL en 24 velas |
| 1 | BUY | la compra toca +3 ATR antes que −2 ATR |
| 2 | SELL | la venta toca −3 ATR antes que +2 ATR |
| −1 | excluida | orden desconocido, sin futuro suficiente o fuera de horario |

## 5. Resultados de una señal (`outcome`)

`PENDING`, `TP`, `SL`, `TIMEOUT` (24 velas sin tocar barreras; puede ganar o perder), `AMBIGUOUS` (SL y TP en la misma vela; contabilizada como SL), `NO_TRADE`.
