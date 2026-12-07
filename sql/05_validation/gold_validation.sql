-- 1. Gold table record counts

SELECT
    table_id AS table_name,
    row_count AS total_records
FROM `medipulse-360.gold.__TABLES__`
ORDER BY table_id;


-- 2. Referential integrity validation

SELECT 'Visit - Patient' AS validation_check,
       COUNT(*) AS failed_records
FROM `medipulse-360.gold.fact_visit` f
LEFT JOIN `medipulse-360.gold.dim_patient` d
ON f.patient_id = d.patient_id
WHERE d.patient_id IS NULL

UNION ALL

SELECT 'Visit - Department', COUNT(*)
FROM `medipulse-360.gold.fact_visit` f
LEFT JOIN `medipulse-360.gold.dim_department` d
ON f.department_id = d.department_id
WHERE d.department_id IS NULL

UNION ALL

SELECT 'Lab - Visit', COUNT(*)
FROM `medipulse-360.gold.fact_lab` f
LEFT JOIN `medipulse-360.gold.fact_visit` v
ON f.visit_id = v.visit_id
WHERE v.visit_id IS NULL

UNION ALL

SELECT 'Pharmacy - Medicine', COUNT(*)
FROM `medipulse-360.gold.fact_pharmacy` f
LEFT JOIN `medipulse-360.gold.dim_medicine` d
ON f.medicine_id = d.medicine_id
WHERE d.medicine_id IS NULL

UNION ALL

SELECT 'Pharmacy - Visit', COUNT(*)
FROM `medipulse-360.gold.fact_pharmacy` f
LEFT JOIN `medipulse-360.gold.fact_visit` v
ON f.visit_id = v.visit_id
WHERE v.visit_id IS NULL

UNION ALL

SELECT 'Bed Occupancy - Department', COUNT(*)
FROM `medipulse-360.gold.fact_bed_occupancy` f
LEFT JOIN `medipulse-360.gold.dim_department` d
ON f.department_id = d.department_id
WHERE d.department_id IS NULL

UNION ALL

SELECT 'Doctor - Department', COUNT(*)
FROM `medipulse-360.gold.dim_doctor` f
LEFT JOIN `medipulse-360.gold.dim_department` d
ON f.department_id = d.department_id
WHERE d.department_id IS NULL

UNION ALL

SELECT 'Ward - Department', COUNT(*)
FROM `medipulse-360.gold.dim_ward` f
LEFT JOIN `medipulse-360.gold.dim_department` d
ON f.department_id = d.department_id
WHERE d.department_id IS NULL;


-- 3. Calculated metric validation

SELECT 'Negative waiting time' AS validation_check,
       COUNT(*) AS failed_records
FROM `medipulse-360.gold.fact_visit`
WHERE waiting_minutes < 0

UNION ALL

SELECT 'Negative length of stay', COUNT(*)
FROM `medipulse-360.gold.fact_visit`
WHERE length_of_stay_days < 0

UNION ALL

SELECT 'Negative lab turnaround', COUNT(*)
FROM `medipulse-360.gold.fact_lab`
WHERE turnaround_minutes < 0

UNION ALL

SELECT 'Negative pharmacy stock', COUNT(*)
FROM `medipulse-360.gold.fact_pharmacy`
WHERE stock_level < 0

UNION ALL

SELECT 'Invalid medicine quantity', COUNT(*)
FROM `medipulse-360.gold.fact_pharmacy`
WHERE quantity <= 0

UNION ALL

SELECT 'Invalid bed occupancy rate', COUNT(*)
FROM `medipulse-360.gold.fact_bed_occupancy`
WHERE estimated_occupancy_rate < 0
   OR estimated_occupancy_rate > 100;


-- 4. Executive KPI verification

SELECT *
FROM `medipulse-360.gold.executive_dashboard`;