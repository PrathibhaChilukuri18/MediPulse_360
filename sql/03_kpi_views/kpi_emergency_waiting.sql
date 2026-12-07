CREATE VIEW `medipulse-360.gold.kpi_emergency_waiting`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:29:22.370Z"
)
AS SELECT
    COUNT(*) AS total_emergency_visits,
    COUNT(waiting_minutes) AS measured_visits,
    ROUND(AVG(waiting_minutes), 2)
        AS avg_waiting_minutes,
    MIN(waiting_minutes) AS min_waiting_minutes,
    MAX(waiting_minutes) AS max_waiting_minutes,
    COUNTIF(waiting_minutes > 30)
        AS visits_waiting_above_30_min,
    ROUND(
        SAFE_DIVIDE(
            COUNTIF(waiting_minutes > 30),
            COUNT(waiting_minutes)
        ) * 100, 2
    ) AS waiting_breach_percentage

FROM `medipulse-360.gold.fact_visit`
WHERE department_id = 'D001';
