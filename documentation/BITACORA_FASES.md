# Bitácora de fases

| Fase | Resultado verificado | Decisión principal |
|---|---|---|
| 1. Auditoría | 84 archivos, 491.839 velas, SHA256 registrado | hora de servidor, no UTC; spread 0 = faltante |
| 2. Exploración | la volatilidad es previsible, la dirección no | normalizar por ATR |
| 3. Variables | 68 calculadas, 61 usadas, sin fuga | descartar \|rho\| > 0,95 |
| 4. Estrategias | 17 evaluadas; ninguna rentable neta en entrenamiento | usarlas solo como descripción |
| 5. Etiquetado | 36 configuraciones; 0,22 % de velas ambiguas | SL 2, TP 3, 24 velas |
| 6. Entrenamiento | tres modelos optimizados y calibrados | log-loss como criterio común |
| 7. Comparación | XGBoost, el más consistente | selección antes de la prueba |
| 8. Fuera de muestra | sin ventaja neta demostrada | `edge_validated = false` |
| 9. Señales | motor igual al notebook (diferencia < 10⁻⁶) | estado `EXPERIMENTAL` |
| 10. Streamlit | servicios y ejemplo ejecutables | contrato en README |
| 11. Empaquetado | pruebas ejecutadas sobre el ZIP extraído | sin datos históricos completos |

## Incidencias y límites
- El notebook y las pruebas se ejecutaron en un entorno Linux en la nube sobre copias de los archivos con SHA256 registrado, no en el equipo Windows de destino. Falta la comprobación local descrita en el README.
- Durante el desarrollo se hizo una prueba rápida de los tres modelos con entrenamiento y validación para comprobar el código. La prueba no se usó para elegir modelos, barreras ni umbrales. Los descriptivos de auditoría y exploración (precio, spread, frecuencia de etiquetas y resultado medio por año) sí cubren todo el periodo.
- El notebook se ejecutó dos veces: la segunda solo añadió textos y corrigió gráficos, con la misma semilla y decisiones.
