CREATE TABLE `medipulse-360.gold.dim_doctor`
(
  doctor_id STRING,
  doctor_name STRING,
  department_id STRING,
  specialization STRING,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:52:34.430Z"
);
