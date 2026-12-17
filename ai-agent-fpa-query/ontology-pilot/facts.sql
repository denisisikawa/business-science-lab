CREATE TEMP VIEW cloud_opex_facts AS
WITH close_rows (period, cost_bucket, forecast_brl, actual_brl, evidence_id) AS (
    SELECT '2026-11', 'Late invoice', 10000, 12400, 'EV-01'
    UNION ALL SELECT '2026-11', 'Run-rate increase', 20000, 23600, 'EV-02'
    UNION ALL SELECT '2026-11', 'Unexplained charge', 5000, 6200, 'EV-03'
    UNION ALL SELECT '2026-11', 'Unchanged baseline', 7000, 7000, NULL
    UNION ALL SELECT '2026-12', 'Reversal of late invoice', 10000, 7600, 'EV-04'
),
evidence (evidence_id, period, cost_bucket, driver, review_status, evidence_note) AS (
    SELECT 'EV-01', '2026-11', 'Late invoice', 'timing', 'approved',
           'Invoice posting moved into November; reversal modeled in December.'
    UNION ALL SELECT 'EV-02', '2026-11', 'Run-rate increase', 'recurring', 'approved',
           'Service owner validated higher recurring usage against the metering record.'
    UNION ALL SELECT 'EV-03', '2026-11', 'Unexplained charge', 'recurring', 'pending',
           'Vendor reconciliation is incomplete; hypothesis is not approved.'
    UNION ALL SELECT 'EV-04', '2026-12', 'Reversal of late invoice', 'timing', 'approved',
           'Offset for EV-01. Do not count the movement as structural savings.'
)
SELECT c.period, c.cost_bucket, c.forecast_brl, c.actual_brl,
       CASE WHEN e.review_status = 'approved' AND e.driver IN ('timing', 'recurring')
            THEN e.driver
            WHEN c.actual_brl = c.forecast_brl THEN 'no_variance'
            ELSE 'unclassified'
       END AS driver_status,
       CASE WHEN e.review_status = 'approved' THEN e.evidence_id END AS approved_evidence_id,
       CASE WHEN e.review_status = 'approved' THEN e.evidence_note END AS approved_evidence_note
FROM close_rows c
LEFT JOIN evidence e
       ON e.evidence_id = c.evidence_id
      AND e.period = c.period
      AND e.cost_bucket = c.cost_bucket;
