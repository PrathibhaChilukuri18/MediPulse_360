CREATE VIEW `medipulse-360.gold.kpi_pharmacy_stockout`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:33:14.328Z"
)
AS WITH latest_stock AS (
    SELECT
        medicine_id,
        stock_level,
        reorder_level,
        issued_at,
        ROW_NUMBER() OVER (
            PARTITION BY medicine_id
            ORDER BY issued_at DESC,
                     prescription_id DESC
        ) AS rn

    FROM `medipulse-360.gold.fact_pharmacy`
)

SELECT
    m.medicine_id,
    m.medicine_name,
    s.stock_level AS current_stock,
    m.reorder_level,
    s.issued_at AS last_stock_update,

    CASE
        WHEN s.stock_level IS NULL THEN 'Unknown'
        WHEN s.stock_level = 0 THEN 'Stockout'
        WHEN s.stock_level <= m.reorder_level
            THEN 'High Risk'
        WHEN s.stock_level <= m.reorder_level * 1.5
            THEN 'Medium Risk'
        ELSE 'Low Risk'
    END AS stockout_risk

FROM `medipulse-360.gold.dim_medicine` m

LEFT JOIN latest_stock s
    ON m.medicine_id = s.medicine_id
    AND s.rn = 1;
