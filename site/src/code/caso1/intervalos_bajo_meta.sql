-- ¿Qué intervalos incumplen la meta de SL (80%) y con cuánto volumen? Prioriza dónde mirar.
WITH base AS (
    SELECT
        q.queue_name,
        i.interval_start,
        SUM(f.offered)                                           AS ofrecidas,
        100.0 * SUM(f.answered_within_20s) / NULLIF(SUM(f.offered), 0) AS sl_pct,
        100.0 * SUM(f.abandoned)            / NULLIF(SUM(f.offered), 0) AS abandono_pct
    FROM fact_intervals f
    JOIN dim_queue    q ON q.queue_id    = f.queue_id
    JOIN dim_interval i ON i.interval_id = f.interval_id
    GROUP BY q.queue_name, i.interval_start
)
SELECT
    queue_name, interval_start, ofrecidas,
    ROUND(sl_pct, 1)       AS sl_pct,
    ROUND(abandono_pct, 1) AS abandono_pct,
    RANK() OVER (PARTITION BY queue_name ORDER BY sl_pct ASC) AS peor_intervalo
FROM base
WHERE sl_pct < 80
ORDER BY queue_name, peor_intervalo;
