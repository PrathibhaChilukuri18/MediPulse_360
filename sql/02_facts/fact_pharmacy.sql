CREATE TABLE `medipulse-360.gold.fact_pharmacy`
(
  prescription_id STRING,
  medicine_id STRING,
  visit_id STRING,
  issue_date DATE,
  issued_at TIMESTAMP,
  quantity INT64,
  opening_stock INT64,
  replenishment_quantity INT64,
  stock_level INT64,
  reorder_level INT64,
  stock_status STRING,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
CLUSTER BY medicine_id
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:05:58.377Z"
);
