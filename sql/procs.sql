USE airquality;

delimiter //

CREATE PROCEDURE toggle_exclude_sitecode (
   _sitecode varchar(255))
BEGIN
    INSERT INTO lonaqn_excluded_sitecodes(SiteCode) VALUES (_sitecode) ON DUPLICATE KEY UPDATE SiteCode = 'DELETE' ;
    DELETE FROM lonaqn_excluded_sitecodes WHERE SiteCode = 'DELETE' ;

END;
//

delimiter ;
