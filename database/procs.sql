USE airquality;

DROP PROCEDURE IF EXISTS toggle_exclude_sitecode;

delimiter //

-- Excludes a site, or removes the exclusion if the site is already excluded
CREATE PROCEDURE toggle_exclude_sitecode (IN _sitecode VARCHAR(255))
BEGIN
    IF EXISTS (SELECT 1 FROM lonaqn_excluded_sitecodes WHERE SiteCode = _sitecode) THEN
        DELETE FROM lonaqn_excluded_sitecodes WHERE SiteCode = _sitecode;
    ELSE
        INSERT INTO lonaqn_excluded_sitecodes (SiteCode) VALUES (_sitecode);
    END IF;
END;
//

delimiter ;
