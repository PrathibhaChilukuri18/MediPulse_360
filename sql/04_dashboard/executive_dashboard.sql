CREATE VIEW `medipulse-360.gold.executive_dashboard`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:36:52.338Z"
)
AS SELECT
    b.total_beds,
    b.occupied_beds,
    b.available_beds,
    b.occupancy_rate,

    e.total_emergency_visits,
    e.avg_waiting_minutes,
    e.waiting_breach_percentage,

    l.total_discharged_inpatients,
    l.avg_length_of_stay_days,

    d.total_doctors,
    d.overall_utilization_percentage,

    t.total_lab_tests,
    t.avg_turnaround_minutes,
    t.sla_breach_percentage,

    p.total_medicines,
    p.high_risk_medicines,
    p.medium_risk_medicines,
    p.out_of_stock_medicines,

    dep.total_departments,
    dep.total_visits,
    dep.active_inpatients,
    dep.high_load_departments,
    dep.critical_load_departments,

    r.eligible_discharges,
    r.readmissions_within_30_days,
    r.readmission_rate_percentage

FROM `medipulse-360.gold.kpi_bed_occupancy` b

CROSS JOIN
`medipulse-360.gold.kpi_emergency_waiting` e

CROSS JOIN
`medipulse-360.gold.kpi_length_of_stay` l

CROSS JOIN (
    SELECT
        COUNT(*) AS total_doctors,
        ROUND(
            SAFE_DIVIDE(
                SUM(consultation_minutes),
                SUM(scheduled_minutes)
            ) * 100, 2
        ) AS overall_utilization_percentage
    FROM `medipulse-360.gold.kpi_doctor_utilization`
) d

CROSS JOIN
`medipulse-360.gold.kpi_lab_turnaround` t

CROSS JOIN (
    SELECT
        COUNT(*) AS total_medicines,
        COUNTIF(stockout_risk = 'High Risk')
            AS high_risk_medicines,
        COUNTIF(stockout_risk = 'Medium Risk')
            AS medium_risk_medicines,
        COUNTIF(stockout_risk = 'Stockout')
            AS out_of_stock_medicines
    FROM `medipulse-360.gold.kpi_pharmacy_stockout`
) p

CROSS JOIN (
    SELECT
        COUNT(*) AS total_departments,
        SUM(total_visits) AS total_visits,
        SUM(active_inpatients) AS active_inpatients,
        COUNTIF(load_status = 'High')
            AS high_load_departments,
        COUNTIF(load_status = 'Critical')
            AS critical_load_departments
    FROM `medipulse-360.gold.kpi_department_load`
) dep

CROSS JOIN
`medipulse-360.gold.kpi_readmission_rate` r;
