CREATE TABLE `medipulse-360.gold.dim_date`
(
  date_id DATE,
  year INT64,
  quarter INT64,
  month_number INT64,
  month_name STRING,
  week_number INT64,
  day INT64,
  day_name STRING,
  is_weekend BOOL,
  created_at TIMESTAMP
)
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T08:55:24.142Z"
);
