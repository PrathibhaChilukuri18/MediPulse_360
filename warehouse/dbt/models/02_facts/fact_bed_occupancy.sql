SELECT
    `date`,
    `department_id`,
    `department_name`,
    `total_beds`,
    `bed_demand`,
    `estimated_occupied_beds`,
    `estimated_available_beds`,
    `excess_demand`,
    `estimated_occupancy_rate`,
    `admissions`,
    `discharges`,
    `source_file`,
    `processed_at`,
    `created_at`
FROM {{ source('gold_base', 'fact_bed_occupancy') }}
