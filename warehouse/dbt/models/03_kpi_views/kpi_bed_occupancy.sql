SELECT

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

FROM {{ source('silver', 'beds') }}
