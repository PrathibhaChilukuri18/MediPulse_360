CREATE TABLE `medipulse-360.gold.fact_visit`
(
  visit_id STRING,
  patient_id STRING,
  department_id STRING,
  visit_date DATE,
  arrival_time TIMESTAMP,
  triage_time TIMESTAMP,
  admission_time TIMESTAMP,
  discharge_time TIMESTAMP,
  visit_type STRING,
  status STRING,
  waiting_minutes INT64,
  length_of_stay_days FLOAT64,
  source_file STRING,
  processed_at TIMESTAMP,
  created_at TIMESTAMP
)
CLUSTER BY department_id, patient_id
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:05:54.151Z"
);
