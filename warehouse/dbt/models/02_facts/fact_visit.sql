SELECT
    `visit_id`,
    `patient_id`,
    `department_id`,
    `visit_date`,
    `arrival_time`,
    `triage_time`,
    `admission_time`,
    `discharge_time`,
    `visit_type`,
    `status`,
    `waiting_minutes`,
    `length_of_stay_days`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'fact_visit') }}
