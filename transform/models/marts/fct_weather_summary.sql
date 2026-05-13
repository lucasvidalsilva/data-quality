{{ config(materialized='table') }}

WITH staging_data AS (
    SELECT * FROM {{ ref('stg_weather') }}
)

SELECT
    city_name,
    ROUND(AVG(temperature_c), 2) AS avg_temp_c,
    MIN(temperature_c) AS min_temp_c,
    MAX(temperature_c) AS max_temp_c,
    ROUND(AVG(humidity_pct), 2) AS avg_humidity_pct,
    MAX(weather_condition) AS latest_condition,
    MAX(captured_at) AS last_update,
    COUNT(*) AS total_readings
FROM staging_data
GROUP BY 1