SELECT
    `department_id`,
    `department_name`,
    `department_capacity`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'dim_department') }}
