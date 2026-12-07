CREATE TABLE `medipulse-360.gold.fact_lab`
(
  lab_id STRING,
  visit_id STRING,
  test_type STRING,
  lab_date DATE,
  ordered_at TIMESTAMP,
  completed_at TIMESTAMP,
  result_status STRING,
  sla_minutes INT64,
  turnaround_minutes INT64,
  sla_status STRING,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
CLUSTER BY test_type
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:05:56.194Z"
);
