CREATE VIEW `medipulse-360.gold.kpi_bed_occupancy`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:28:09.986Z"
)
AS SELECT
    COUNT(*) AS total_beds,
    COUNTIF(status = 'Occupied') AS occupied_beds,
    COUNTIF(status = 'Available') AS available_beds,
    COUNTIF(status = 'Maintenance') AS maintenance_beds,
    ROUND(
        SAFE_DIVIDE(
            COUNTIF(status = 'Occupied'),
            COUNT(*)
        ) * 100, 2
    ) AS occupancy_rate
FROM `medipulse-360.silver.beds`;
