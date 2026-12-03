-- Productividad por agente en el periodo: ocupación, utilización, adherencia y shrinkage.
-- Datos sintéticos. Base: fact_agent_day (un registro por agente y día).
SELECT
    a.agent_id,
    a.agent_name,
    q.queue_name                                              AS cola,
    SUM(f.calls_handled)                                      AS llamadas,
    ROUND(1.0 * (SUM(f.on_call_sec) + SUM(f.acw_sec))
          / NULLIF(SUM(f.on_call_sec) + SUM(f.acw_sec) + SUM(f.available_sec), 0) * 100, 1) AS ocupacion_pct,
    ROUND(100.0 * (SUM(f.on_call_sec) + SUM(f.acw_sec))
          / NULLIF(SUM(f.logged_in_sec), 0), 1)               AS utilizacion_pct,
    ROUND(100.0 * (1 - 1.0 * SUM(f.out_of_adherence_sec)
          / NULLIF(SUM(f.scheduled_sec), 0)), 1)              AS adherencia_pct,
    ROUND(100.0 * (SUM(f.scheduled_sec) - SUM(f.logged_in_sec)
          + SUM(f.aux_break_sec + f.aux_lunch_sec + f.aux_training_sec + f.aux_coaching_sec
              + f.aux_meeting_sec + f.aux_bathroom_sec + f.aux_other_sec))
          / NULLIF(SUM(f.scheduled_sec), 0), 1)               AS shrinkage_pct
FROM fact_agent_day f
JOIN dim_agent a ON a.agent_id = f.agent_id
JOIN dim_queue q ON q.queue_id = f.queue_id
GROUP BY a.agent_id, a.agent_name, q.queue_name
HAVING SUM(f.scheduled_sec) > 0
ORDER BY adherencia_pct ASC;
