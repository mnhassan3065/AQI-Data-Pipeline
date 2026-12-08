USE airquality;
SELECT DISTINCT concat('./catch/xmltojson.sh -s ', SiteCode,
                       ' -a ', DATE_FORMAT(CURDATE() - INTERVAL 3 DAY, '%d-%m-%Y'),
                       ' -b ', DATE_FORMAT(CURDATE(), '%d-%m-%Y')) AS cmd
FROM vw_lonaqn_getincludelist ;
