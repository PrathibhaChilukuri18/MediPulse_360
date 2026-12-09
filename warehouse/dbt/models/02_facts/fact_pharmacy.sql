SELECT
    `prescription_id`,
    `medicine_id`,
    `visit_id`,
    `issue_date`,
    `issued_at`,
    `quantity`,
    `opening_stock`,
    `replenishment_quantity`,
    `stock_level`,
    `reorder_level`,
    `stock_status`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'fact_pharmacy') }}
