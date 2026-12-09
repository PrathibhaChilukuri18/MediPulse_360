SELECT
    `shift_id`,
    `shift_name`,
    `start_time`,
    `end_time`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'dim_shift') }}
