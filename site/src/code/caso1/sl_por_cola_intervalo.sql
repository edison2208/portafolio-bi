-- Nivel de servicio (SL 80/20), ASA y abandono por cola e intervalo de 30 min.
-- Datos sintéticos. Compatible con PostgreSQL / DuckDB / SQL Server (ajustar CAST si hace falta).
SELECT
    q.queue_name                                        AS cola,
    i.interval_start                                    AS intervalo,
    SUM(f.offered)                                      AS ofrecidas,
    SUM(f.answered)                                     AS atendidas,
    ROUND(100.0 * SUM(f.answered_within_20s)
          / NULLIF(SUM(f.offered), 0), 1)               AS sl_pct,         -- % atendidas en <= 20 s sobre ofrecidas
    ROUND(1.0 * SUM(f.answer_wait_total_sec)
          / NULLIF(SUM(f.answered), 0), 1)              AS asa_seg,        -- velocidad promedio de respuesta
    ROUND(100.0 * SUM(f.abandoned)
          / NULLIF(SUM(f.offered), 0), 1)               AS abandono_pct,
    ROUND(1.0 * SUM(f.handle_time_sec)
          / NULLIF(SUM(f.answered), 0), 0)              AS aht_seg
FROM fact_intervals f
JOIN dim_queue    q ON q.queue_id    = f.queue_id
JOIN dim_interval i ON i.interval_id = f.interval_id
JOIN dim_date     d ON d.date_key    = f.date_key
WHERE d.is_open = 1
GROUP BY q.queue_name, i.interval_id, i.interval_start
ORDER BY q.queue_name, i.interval_id;
