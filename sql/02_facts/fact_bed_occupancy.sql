CREATE TABLE `medipulse-360.gold.fact_bed_occupancy`
(
  date DATE,
  department_id STRING,
  department_name STRING,
  total_beds INT64,
  bed_demand INT64,
  estimated_occupied_beds INT64,
  estimated_available_beds INT64,
  excess_demand INT64,
  estimated_occupancy_rate FLOAT64,
  admissions INT64,
  discharges INT64,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:59:13.585Z"
);
