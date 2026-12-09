SELECT
    `medicine_id`,
    `medicine_name`,
    `reorder_level`,
    `critical_medicine`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'dim_medicine') }}
