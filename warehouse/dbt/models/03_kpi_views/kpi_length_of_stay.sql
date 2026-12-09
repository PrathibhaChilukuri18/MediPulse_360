SELECT

    COUNT(*) AS total_discharged_inpatients,

    ROUND(AVG(length_of_stay_days), 2)

        AS avg_length_of_stay_days,

    ROUND(MIN(length_of_stay_days), 2)

        AS min_length_of_stay_days,

    ROUND(MAX(length_of_stay_days), 2)

        AS max_length_of_stay_days,

    ROUND(SUM(length_of_stay_days), 2)

        AS total_patient_days



FROM {{ ref('fact_visit') }}



WHERE visit_type = 'Inpatient'

    AND status = 'Discharged'

    AND length_of_stay_days IS NOT NULL
