CREATE TABLE `medipulse-360.gold.dim_shift`
(
  shift_id STRING,
  shift_name STRING,
  start_time TIME,
  end_time TIME,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:56:11.719Z"
);
