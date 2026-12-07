CREATE VIEW `medipulse-360.gold.kpi_department_load`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:34:14.750Z"
)
AS WITH patient_load AS (
    SELECT
        department_id,
        COUNT(*) AS total_visits,
        COUNTIF(visit_type = 'Inpatient')
            AS inpatient_visits,
        COUNTIF(visit_type = 'Outpatient')
            AS outpatient_visits,
        COUNTIF(
            visit_type = 'Inpatient'
            AND status = 'Active'
        ) AS active_inpatients,
        ROUND(AVG(waiting_minutes), 2)
            AS avg_waiting_minutes
    FROM `medipulse-360.gold.fact_visit`
    GROUP BY department_id
),

bed_capacity AS (
    SELECT
        department_id,
        COUNT(*) AS total_beds,
        COUNTIF(status = 'Occupied')
            AS occupied_beds,
        COUNTIF(status = 'Available')
            AS available_beds
    FROM `medipulse-360.silver.beds`
    GROUP BY department_id
)

SELECT
    d.department_id,
    d.department_name,
    p.total_visits,
    p.inpatient_visits,
    p.outpatient_visits,
    p.active_inpatients,
    p.avg_waiting_minutes,
    b.total_beds,
    b.occupied_beds,
    b.available_beds,

    ROUND(
        SAFE_DIVIDE(
            b.occupied_beds,
            b.total_beds
        ) * 100, 2
    ) AS department_load_percentage,

    CASE
        WHEN b.total_beds IS NULL
            OR b.total_beds = 0 THEN 'Unknown'
        WHEN SAFE_DIVIDE(
            b.occupied_beds, b.total_beds
        ) >= 0.90 THEN 'Critical'
        WHEN SAFE_DIVIDE(
            b.occupied_beds, b.total_beds
        ) >= 0.75 THEN 'High'
        ELSE 'Normal'
    END AS load_status

FROM `medipulse-360.gold.dim_department` d

LEFT JOIN patient_load p
    ON d.department_id = p.department_id

LEFT JOIN bed_capacity b
    ON d.department_id = b.department_id;
