USE airquality;

-- Per site, pollutant and day: how many of the 24 hours have real data
-- Values below 0 are instrument noise: counted in hours_negative, treated as 0 in the mean
CREATE OR REPLACE VIEW vw_lonaqn_daily_capture AS
SELECT SiteCode,
       Species,
       DATE(MeasurementDateGMT)          AS MeasurementDate,
       COUNT(Data)                       AS hours_with_data,
       ROUND(100 * COUNT(Data) / 24, 1)  AS capture_pct,
       ROUND(AVG(GREATEST(Data, 0)), 1)  AS daily_mean,
       SUM(Data < 0)                     AS hours_negative
FROM lonaqn_sensordata_staging
GROUP BY SiteCode, Species, DATE(MeasurementDateGMT);

-- Only days with at least 18 of 24 hours (75%): safe to use for the forecast
CREATE OR REPLACE VIEW vw_lonaqn_daily_valid AS
SELECT *
FROM vw_lonaqn_daily_capture
WHERE hours_with_data >= 18;
