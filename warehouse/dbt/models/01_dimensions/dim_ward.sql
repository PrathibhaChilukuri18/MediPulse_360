SELECT
    `ward_id`,
    `ward_name`,
    `department_id`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'dim_ward') }}
