SELECT
    `patient_id`,
    `age_band`,
    `gender_band`,
    `city`,
    `risk_group`,
    `registration_date`,
    `created_at`
FROM {{ source('gold_base', 'dim_patient') }}
