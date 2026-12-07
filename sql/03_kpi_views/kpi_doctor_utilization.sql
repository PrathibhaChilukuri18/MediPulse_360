CREATE VIEW `medipulse-360.gold.kpi_doctor_utilization`
OPTIONS(
  expiration_timestamp=TIMESTAMP "2027-02-05T09:30:48.488Z"
)
AS WITH consultation AS (
    SELECT
        doctor_id,
        COUNT(*) AS completed_appointments,
        SUM(
            TIMESTAMP_DIFF(
                consultation_end,
                consultation_start,
                MINUTE
            )
        ) AS consultation_minutes
    FROM `medipulse-360.silver.appointments`
    WHERE status = 'Completed'
    GROUP BY doctor_id
),

working_hours AS (
    SELECT
        staff_id AS doctor_id,
        SUM(
            TIMESTAMP_DIFF(
                shift_end,
                shift_start,
                MINUTE
            )
        ) AS scheduled_minutes
    FROM `medipulse-360.silver.staff`
    WHERE role = 'Doctor'
    GROUP BY staff_id
)

SELECT
    d.doctor_id,
    d.doctor_name,
    d.department_id,
    COALESCE(c.completed_appointments, 0)
        AS completed_appointments,
    COALESCE(c.consultation_minutes, 0)
        AS consultation_minutes,
    w.scheduled_minutes,
    ROUND(
        SAFE_DIVIDE(
            COALESCE(c.consultation_minutes, 0),
            w.scheduled_minutes
        ) * 100, 2
    ) AS utilization_percentage

FROM `medipulse-360.gold.dim_doctor` d

LEFT JOIN consultation c
    ON d.doctor_id = c.doctor_id

LEFT JOIN working_hours w
    ON d.doctor_id = w.doctor_id;
