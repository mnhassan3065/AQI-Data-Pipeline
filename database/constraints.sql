USE airquality;

-- Every reading must belong to a known site
ALTER TABLE lonaqn_sensordata_staging
  ADD CONSTRAINT fk_reading_site
  FOREIGN KEY (SiteCode) REFERENCES lonaqn_staging (SiteCode)
  ON UPDATE CASCADE ON DELETE RESTRICT;

-- Only a known site can be excluded; removing a site removes its exclusion
ALTER TABLE lonaqn_excluded_sitecodes
  ADD CONSTRAINT fk_excluded_site
  FOREIGN KEY (SiteCode) REFERENCES lonaqn_staging (SiteCode)
  ON UPDATE CASCADE ON DELETE CASCADE;
