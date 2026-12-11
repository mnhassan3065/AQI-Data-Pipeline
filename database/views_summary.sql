
-- Daily min / max / mean per site and pollutant, valid days only (18+ hours)
CREATE OR REPLACE VIEW vw_lonaqn_daily_minmax AS
SELECT SiteCode, Species, DATE(MeasurementDateGMT) AS MeasurementDate,
       ROUND(MIN(GREATEST(Data, 0)), 1) AS daily_min,
       ROUND(MAX(Data), 1)              AS daily_max,
       ROUND(AVG(GREATEST(Data, 0)), 1) AS daily_mean
FROM lonaqn_sensordata_staging
GROUP BY SiteCode, Species, DATE(MeasurementDateGMT)
HAVING COUNT(Data) >= 18;

-- NO2 DAQI band per hour (DAQI uses the hourly mean for NO2)
CREATE OR REPLACE VIEW vw_lonaqn_no2_hourly_band AS
SELECT SiteCode, MeasurementDateGMT, Data AS no2,
       CASE
         WHEN ROUND(Data) <= 200 THEN 'Low'
         WHEN ROUND(Data) <= 400 THEN 'Moderate'
         WHEN ROUND(Data) <= 600 THEN 'High'
         ELSE 'Very high'
       END AS daqi_band
FROM lonaqn_sensordata_staging
WHERE Species = 'Nitrogen Dioxide' AND Data IS NOT NULL;

-- PM2.5 / PM10 DAQI band per valid day (DAQI uses the daily mean for PM)
CREATE OR REPLACE VIEW vw_lonaqn_pm_daily_band AS
SELECT SiteCode, Species, MeasurementDate, daily_mean,
       CASE
         WHEN Species = 'PM2.5 Particulate' AND ROUND(daily_mean) <= 35  THEN 'Low'
         WHEN Species = 'PM2.5 Particulate' AND ROUND(daily_mean) <= 53  THEN 'Moderate'
         WHEN Species = 'PM2.5 Particulate' AND ROUND(daily_mean) <= 70  THEN 'High'
         WHEN Species = 'PM2.5 Particulate'                              THEN 'Very high'
         WHEN Species = 'PM10 Particulate'  AND ROUND(daily_mean) <= 50  THEN 'Low'
         WHEN Species = 'PM10 Particulate'  AND ROUND(daily_mean) <= 75  THEN 'Moderate'
         WHEN Species = 'PM10 Particulate'  AND ROUND(daily_mean) <= 100 THEN 'High'
         ELSE 'Very high'
       END AS daqi_band
FROM vw_lonaqn_daily_valid
WHERE Species IN ('PM2.5 Particulate', 'PM10 Particulate');

-- NO2 hours above 200 (outside the DAQI Low band), per site
CREATE OR REPLACE VIEW vw_lonaqn_no2_exceedances AS
SELECT SiteCode, COUNT(*) AS hours_above_200
FROM lonaqn_sensordata_staging
WHERE Species = 'Nitrogen Dioxide' AND Data > 200
GROUP BY SiteCode
HAVING COUNT(*) > 0;

-- Sites with data for ALL four forecast pollutants (relational division)
CREATE OR REPLACE VIEW vw_lonaqn_sites_all_forecast_species AS
SELECT SiteCode
FROM lonaqn_sensordata_staging
WHERE Species IN ('Nitrogen Dioxide', 'PM10 Particulate', 'PM2.5 Particulate', 'Ozone')
  AND Data IS NOT NULL
GROUP BY SiteCode
HAVING COUNT(DISTINCT Species) = 4;
