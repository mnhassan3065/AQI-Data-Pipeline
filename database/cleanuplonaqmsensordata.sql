
START TRANSACTION;

DELETE FROM lonaqn_sensordata_staging
WHERE SiteCode IN (SELECT SiteCode FROM lonaqn_excluded_sitecodes);

COMMIT;
