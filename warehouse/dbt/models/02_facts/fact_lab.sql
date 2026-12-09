SELECT
    `lab_id`,
    `visit_id`,
    `test_type`,
    `lab_date`,
    `ordered_at`,
    `completed_at`,
    `result_status`,
    `sla_minutes`,
    `turnaround_minutes`,
    `sla_status`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'fact_lab') }}
