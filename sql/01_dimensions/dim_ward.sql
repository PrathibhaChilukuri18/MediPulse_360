CREATE TABLE `medipulse-360.gold.dim_ward`
(
  ward_id STRING,
  ward_name STRING,
  department_id STRING,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:54:08.809Z"
);
