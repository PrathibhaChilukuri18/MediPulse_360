CREATE TABLE `medipulse-360.gold.dim_department`
(
  department_id STRING,
  department_name STRING,
  department_capacity INT64,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:53:38.608Z"
);
