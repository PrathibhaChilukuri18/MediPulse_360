SELECT
    `doctor_id`,
    `doctor_name`,
    `department_id`,
    `specialization`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'dim_doctor') }}
