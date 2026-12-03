# Generador de datos sintéticos de contact center

> **Datos sintéticos.** Todo lo que produce este script es inventado con números aleatorios y una semilla fija.
> No contiene datos de ningún empleador ni de personas reales. Cualquier parecido con una operación real es coincidencia.

El dataset completo de 90 días ya está en `entregables/john-zapata-datos-sinteticos-v1.zip`,
con un diccionario de datos en español. No hace falta ejecutar este script para usar el portafolio:
está aquí para auditar o regenerar los mismos CSV con la semilla 42.

## Uso rápido

```bash
cd data-generator
pip install -r requirements.txt          # pandas, numpy
python generate.py                        # 2026-01-01 a 2026-03-31, 4 colas, 240 agentes -> output/
python validate.py                        # imprime KPIs y chequeos de plausibilidad
```

Opciones:

| Argumento | Por defecto | Qué hace |
|---|---|---|
| `--start` / `--end` | 2026-01-01 / 2026-03-31 | Rango de fechas |
| `--queues` | `Ventas,Soporte,Cobranza,Retención` | Colas a simular (subconjunto de las 4) |
| `--agents` | 240 | Número de agentes (se reparten por cola según un peso) |
| `--seed` | 42 | Misma semilla = mismos CSV, siempre |
| `--out` | `output` | Carpeta de salida (ignorada por git) |

`sample/` trae una semana (2026-02-02 a 02-08) ya generada para mirar la estructura sin ejecutar nada
(`python generate.py --start 2026-02-02 --end 2026-02-08 --out sample`). El resultado de `validate.py`
sobre la corrida completa está en `validation_full_output.txt`, y sobre la muestra en `validation_sample.txt`.

## Modelo estrella

```
dim_date ─┐
dim_interval ─┼─ fact_intervals ─── dim_queue
          │
dim_date ─┼─ fact_agent_interval ─ dim_agent ─ dim_queue / dim_shift
dim_interval ┘   (fact_agent_day = resumen diario del anterior)
```

| Tabla | Grano | Columnas clave |
|---|---|---|
| `fact_intervals` | fecha × intervalo de 30 min × cola | `offered`, `answered`, `abandoned`, `answered_within_20s`, `handle_time_sec`, `talk_sec`, `hold_sec`, `acw_sec`, `answer_wait_total_sec`, `abandon_wait_total_sec`, `longest_wait_sec` |
| `fact_agent_interval` | fecha × intervalo × agente | `scheduled_sec`, `logged_in_sec`, `available_sec`, `on_call_sec` (talk+hold), `acw_sec`, `aux_*_sec` (pausa, almuerzo, capacitación, coaching, reunión, baño, otro), `out_of_adherence_sec`, `calls_handled` |
| `fact_agent_day` | fecha × agente | Suma de lo anterior por día |
| `dim_date` | día | año, mes (español), día de la semana, `is_weekend`, `is_holiday` (festivos Colombia 2026), `is_open` |
| `dim_interval` | 0-47 | `interval_start` ("07:30"), hora, franja |
| `dim_queue` | cola | metas: SL 80% en 20 s, AHT objetivo, % abandono objetivo |
| `dim_agent` | agente | nombre ficticio, cola, turno, equipo, antigüedad, `skill_factor` |
| `dim_shift` | turno | A Mañana 07:00-15:30, B Intermedio 11:00-19:30, C Tarde 12:30-21:00 |

Reglas de integridad que `validate.py` comprueba: `answered + abandoned = offered`,
`talk + hold + acw = handle_time`, `answered_within_20s <= answered`.

## La lógica, paso a paso (para poder explicarla)

1. **Dimensiones.** Se crean calendario, intervalos, colas, turnos y agentes (nombres ficticios al azar,
   cada agente con cola y turno fijos). Hay 4 colas con AHT objetivo distinto:
   Ventas ~380 s, Soporte ~540 s, Cobranza ~300 s, Retención ~450 s.
2. **Horario de operación.** Lunes a viernes 07:00-21:00, sábado 08:00-14:00; domingos y festivos cerrado.
3. **Programación de agentes.** Cada agente trabaja su turno, con 1 día libre fijo entre semana (o sábado) y
   un sábado de cada dos. El almuerzo y las dos pausas se escalonan al azar para no dejar la cola vacía.
4. **Eventos reales de un día de operación.** Ausentismo no planeado (4,5% de los turnos), llegadas tarde (8%),
   salidas anticipadas (2%), capacitación, coaching y reuniones (≈5% de intervalos), baños y auxiliares sin
   autorización. Eso alimenta **adherencia** (tiempo fuera de lo programado) y **shrinkage**.
5. **Volumen de llamadas.** Para cada cola e intervalo:
   `llamadas esperadas = capacidad (agentes-equivalentes) × 1800 s / AHT × ocupación objetivo`.
   La ocupación objetivo se modula con:
   un **perfil intradía** por cola (Ventas: dos picos 10:30 y 15:30; Soporte: pico de mañana; Cobranza:
   mediodía; Retención: tarde), un **factor por día de la semana** (lunes más alto, sábado más bajo) y
   **ruido diario** (±5%). Después se sortea con una **Poisson** (la llegada de llamadas es aleatoria).
   *Atajo de modelado:* el volumen se calibra contra la capacidad para que los KPI salgan plausibles. En una
   operación real ocurre al revés (el volumen llega y WFM dimensiona), pero el resultado, un SL que cae cuando
   hay picos o ausentismo, es el mismo.
6. **Servicio (Erlang C).** Con las llamadas ofrecidas (A = erlangs de carga) y los agentes realmente
   disponibles (N): probabilidad de espera `Pw = ErlangC(N, A)`;
   `SL(20s) = 1 − Pw·e^(−(N−A)·20/AHT)`; espera media de quien espera `= AHT/(N−A)`.
   `answered_within_20s` sale de una binomial con ese SL.
7. **Abandono que sube con la espera.** `P(abandono) ≈ Pw × espera/(espera + paciencia)`, con paciencia media
   por cola (120-240 s). Si la carga supera a los agentes, la espera se dispara y el abandono sube.
8. **Handle time.** Por llamada es lognormal (la mayoría cortas, algunas muy largas) con coeficiente de
   variación por cola; el intervalo suma las llamadas. Se reparte en talk ≈ 77%, hold ≈ 7%, ACW ≈ 16%.
9. **Reparto a agentes.** El tiempo de talk/hold/ACW de la cola se reparte entre los agentes con capacidad
   en ese intervalo; lo que sobra es `available_sec` (tiempo disponible sin llamada). De ahí sale la **ocupación**.

## Definiciones de KPI usadas en los tableros

| KPI | Fórmula |
|---|---|
| AHT | `SUM(handle_time_sec) / SUM(answered)` |
| SL % | `SUM(answered_within_20s) / SUM(offered)` (convención 80/20 sobre ofrecidas) |
| ASA | `SUM(answer_wait_total_sec) / SUM(answered)` |
| Abandono % | `SUM(abandoned) / SUM(offered)` |
| Ocupación | `(on_call + acw) / (on_call + acw + available)` |
| Adherencia | `1 − SUM(out_of_adherence_sec) / SUM(scheduled_sec)` |
| Shrinkage | `(scheduled − logged_in + SUM(aux_*)) / scheduled` |
| Utilización | `(on_call + acw) / logged_in` |

Resultado con la corrida por defecto (ver `validation_full_output.txt`): SL ≈ 74%, abandono ≈ 6%, ocupación ≈ 74%,
adherencia ≈ 94%, shrinkage ≈ 20%, AHT ≈ 417 s.

## Limitaciones honestas

- Es un modelo simple: una sola habilidad por agente, sin desborde entre colas, sin llamadas repetidas ni
  reintentos de quien abandonó. Úsalo para mostrar análisis, no para afirmar nada sobre una operación real.
- Retención tiene el SL y la ocupación más bajos porque es la cola más pequeña (pocos agentes ⇒ Erlang menos eficiente).
  Es un hallazgo que se puede explicar con la teoría de colas.
- Los festivos están cargados solo para 2026.
- `date_key` (AAAAMMDD) es la llave de relación; `date` se incluye por comodidad.
