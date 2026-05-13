{{ config(materialized='view') }}

WITH raw_data AS (
    SELECT * FROM {{ source('raw', 'raw_weather') }}
)

SELECT
    LOWER(city) AS city_name,
    CAST(temp AS DOUBLE) AS temperature_c,
    CAST(humidity AS INTEGER) AS humidity_pct,
    CAST(pressure AS INTEGER) AS pressure_hpa,
    LOWER(condition) AS weather_condition,
    CAST(ingested_at AS TIMESTAMP) AS captured_at
FROM raw_data