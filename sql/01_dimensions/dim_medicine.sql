CREATE TABLE `medipulse-360.gold.dim_medicine`
(
  medicine_id STRING,
  medicine_name STRING,
  reorder_level INT64,
  critical_medicine BOOL,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:54:47.978Z"
);
