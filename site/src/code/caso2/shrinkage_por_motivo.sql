-- ¿A dónde se va el tiempo programado? Shrinkage desglosado por motivo y cola.
SELECT
    q.queue_name AS cola,
    ROUND(100.0 * SUM(f.aux_break_sec)    / SUM(f.scheduled_sec), 2) AS pausas_pct,
    ROUND(100.0 * SUM(f.aux_lunch_sec)    / SUM(f.scheduled_sec), 2) AS almuerzo_pct,
    ROUND(100.0 * SUM(f.aux_training_sec) / SUM(f.scheduled_sec), 2) AS capacitacion_pct,
    ROUND(100.0 * SUM(f.aux_coaching_sec) / SUM(f.scheduled_sec), 2) AS coaching_pct,
    ROUND(100.0 * SUM(f.aux_meeting_sec)  / SUM(f.scheduled_sec), 2) AS reuniones_pct,
    ROUND(100.0 * SUM(f.aux_bathroom_sec) / SUM(f.scheduled_sec), 2) AS bano_pct,
    ROUND(100.0 * SUM(f.aux_other_sec)    / SUM(f.scheduled_sec), 2) AS otros_pct,
    ROUND(100.0 * (SUM(f.scheduled_sec) - SUM(f.logged_in_sec)) / SUM(f.scheduled_sec), 2) AS ausentismo_y_tardanzas_pct
FROM fact_agent_day f
JOIN dim_queue q ON q.queue_id = f.queue_id
GROUP BY q.queue_name
ORDER BY q.queue_name;
