CREATE TABLE `medipulse-360.gold.dim_patient`
(
  patient_id STRING,
  age_band STRING,
  gender_band STRING,
  city STRING,
  risk_group STRING,
  registration_date DATE,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:51:47.998Z"
);
