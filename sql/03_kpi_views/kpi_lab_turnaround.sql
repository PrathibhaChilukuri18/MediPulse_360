CREATE VIEW `medipulse-360.gold.kpi_lab_turnaround`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:32:19.683Z"
)
AS SELECT
    COUNT(*) AS total_lab_tests,

    COUNT(turnaround_minutes)
        AS completed_tests,

    COUNTIF(completed_at IS NULL)
        AS pending_tests,

    ROUND(AVG(turnaround_minutes), 2)
        AS avg_turnaround_minutes,

    MIN(turnaround_minutes)
        AS min_turnaround_minutes,

    MAX(turnaround_minutes)
        AS max_turnaround_minutes,

    COUNTIF(sla_status = 'Within SLA')
        AS tests_within_sla,

    COUNTIF(sla_status = 'Breached')
        AS tests_breached_sla,

    ROUND(
        SAFE_DIVIDE(
            COUNTIF(sla_status = 'Breached'),
            COUNT(turnaround_minutes)
        ) * 100, 2
    ) AS sla_breach_percentage

FROM `medipulse-360.gold.fact_lab`;
