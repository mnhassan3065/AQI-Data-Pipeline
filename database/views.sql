USE airquality;

CREATE OR REPLACE VIEW vw_lonaqn_sitesensordatatb AS SELECT a.SiteCode, a.SiteName, a.SiteType, a.LocalAuthorityCode, a.LocalAuthorityName, a.DateOpened, a.DateClosed, a.Latitude, a.Longitude, a.LatitudeWGS84, a.LongitudeWGS84, a.DisplayOffsetX, a.DisplayOffsetY, a.DataOwner, a.DataManager, a.SiteLink, b.MeasurementDateGMT, b.Species, b.Unit, b.Data FROM lonaqn_staging a JOIN lonaqn_sensordata_staging b ON a.SiteCode = b.SiteCode;

CREATE OR REPLACE VIEW vw_lonaqn_activesites AS SELECT SiteCode, SiteName, Longitude, Latitude FROM lonaqn_staging WHERE DateClosed IS NULL AND DateOpened IS NOT NULL;

CREATE OR REPLACE VIEW vw_lonaqn_inactivesites AS SELECT SiteCode, SiteName, Longitude, Latitude FROM lonaqn_staging WHERE DateClosed IS NOT NULL OR DateOpened IS NULL;

CREATE OR REPLACE VIEW vw_lonaqn_getexcludelisttb AS SELECT a.SiteCode, b.SiteCode AS ExcludedSiteCode FROM vw_lonaqn_activesites a LEFT OUTER JOIN lonaqn_excluded_sitecodes b ON a.SiteCode = b.SiteCode ;

CREATE OR REPLACE VIEW vw_lonaqn_getincludelist AS SELECT a.SiteCode FROM vw_lonaqn_activesites a WHERE NOT EXISTS ( SELECT 1 FROM lonaqn_excluded_sitecodes e WHERE e.SiteCode = a.SiteCode ) ;

CREATE OR REPLACE VIEW vw_lonaqn_getactivesensorsnodata AS SELECT s.SiteCode, COUNT(*) AS sitecodecount FROM lonaqn_sensordata_staging s JOIN vw_lonaqn_activesites a ON a.SiteCode = s.SiteCode GROUP BY s.SiteCode HAVING COUNT(s.Data) = 0 ;
