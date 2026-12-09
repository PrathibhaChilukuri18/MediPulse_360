SELECT
    `date_id`,
    `year`,
    `quarter`,
    `month_number`,
    `month_name`,
    `week_number`,
    `day`,
    `day_name`,
    `is_weekend`,
    `created_at`
FROM {{ source('gold_base', 'dim_date') }}
