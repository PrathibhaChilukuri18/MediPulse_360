CREATE VIEW `medipulse-360.gold.kpi_readmission_rate`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:35:48.164Z"
)
AS WITH data_cutoff AS (
    SELECT MAX(arrival_time) AS cutoff_time
    FROM `medipulse-360.gold.fact_visit`
),

eligible_discharges AS (
    SELECT
        v.visit_id,
        v.patient_id,
        v.discharge_time
    FROM `medipulse-360.gold.fact_visit` v
    CROSS JOIN data_cutoff c
    WHERE v.visit_type = 'Inpatient'
        AND v.status = 'Discharged'
        AND v.discharge_time IS NOT NULL
        AND v.discharge_time <=
            TIMESTAMP_SUB(c.cutoff_time, INTERVAL 30 DAY)
),

readmissions AS (
    SELECT
        d.visit_id,
        MIN(v.admission_time) AS next_admission
    FROM eligible_discharges d
    LEFT JOIN `medipulse-360.gold.fact_visit` v
        ON d.patient_id = v.patient_id
        AND d.visit_id != v.visit_id
        AND v.visit_type = 'Inpatient'
        AND v.admission_time > d.discharge_time
        AND v.admission_time <=
            TIMESTAMP_ADD(d.discharge_time, INTERVAL 30 DAY)
    GROUP BY d.visit_id
)

SELECT
    COUNT(*) AS eligible_discharges,

    COUNTIF(next_admission IS NOT NULL)
        AS readmissions_within_30_days,

    COUNTIF(next_admission IS NULL)
        AS no_readmission_within_30_days,

    ROUND(
        SAFE_DIVIDE(
            COUNTIF(next_admission IS NOT NULL),
            COUNT(*)
        ) * 100, 2
    ) AS readmission_rate_percentage

FROM readmissions;
