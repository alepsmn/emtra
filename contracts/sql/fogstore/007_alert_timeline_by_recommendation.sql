-- WP9 9.5.6 (DEVIATIONS 39): one row per recommendation of the alert; the decision appears
-- only on the row of the recommendation it was taken on, its recovery on the same row.
-- Same columns as in 004_views.sql, so the grants of 006 are kept.
CREATE OR REPLACE VIEW v_alert_timeline AS
SELECT a.alert_id, a.line_id, a.direction_id, a.segment_id, a.state, a.level,
       a.opened_at, a.closed_at,
       r.recommendation_id, r.event_time AS recommended_at, r.fallback,
       d.decision_id, d.decided_at, d.choice, d.action,
       v.status AS recovery_status, v.recovered_at, v.recovery_time_s,
       v.damping_sim_mean
FROM alerts a
LEFT JOIN recommendations r USING (alert_id)
LEFT JOIN decisions d ON d.recommendation_id = r.recommendation_id
LEFT JOIN recoveries v ON v.decision_id = d.decision_id;
