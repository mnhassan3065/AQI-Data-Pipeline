USE airquality;

CREATE VIEW vw_lonaqn_sitesensordatatb AS SELECT a.*, b.MeasurementDateGMT, b.Species, b.Unit, b.Data FROM lonaqn_staging a, lonaqn_sensordata_staging b
WHERE a.sitecode = b.sitecode;

CREATE VIEW vw_lonaqn_activesites AS SELECT DISTINCT SiteCode, SiteName, Longitude, Latitude FROM lonaqn_staging WHERE DateClosed IS NULL AND DateOpened IS NOT NULL;

CREATE VIEW vw_lonaqn_inactivesites AS SELECT DISTINCT SiteCode, SiteName, Longitude, Latitude FROM lonaqn_staging WHERE DateClosed IS NOT NULL OR DateOpened IS NULL;

CREATE VIEW vw_lonaqn_getexcludelisttb AS SELECT a.SiteCode, b.SiteCode AS ExcludedSiteCode FROM vw_lonaqn_activesites a LEFT OUTER JOIN lonaqn_excluded_sitecodes b ON a.SiteCode = b.SiteCode ;

CREATE VIEW vw_lonaqn_getincludelist AS SELECT a.SiteCode FROM vw_lonaqn_activesites a WHERE a.SiteCode NOT IN ( SELECT SiteCode FROM lonaqn_excluded_sitecodes ) ;

CREATE VIEW vw_lonaqn_getactivesensorsnodata AS SELECT DISTINCT a.sitecode, a.sitecodecount FROM (SELECT sitecode, count(sitecode) AS sitecodecount FROM lonaqn_sensordata_staging WHERE data IS NULL GROUP BY sitecode) a , (SELECT sitecode, count(sitecode) AS sitecodecount FROM lonaqn_sensordata_staging GROUP BY sitecode) b WHERE a.sitecode = b.sitecode AND a.sitecodecount = b.sitecodecount ;

