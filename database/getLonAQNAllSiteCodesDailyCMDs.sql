
-- Emit one shell command per included site. Site codes are constrained to
-- alphanumeric values and quoted, so a malicious database value cannot inject
-- shell syntax when the generated script runs.
SELECT DISTINCT CONCAT(
           './catch/xmltojson.sh -s ''', SiteCode, '''',
           ' -a ''', DATE_FORMAT(CURDATE() - INTERVAL 3 DAY, '%d-%m-%Y'), '''',
           ' -b ''', DATE_FORMAT(CURDATE(), '%d-%m-%Y'), ''''
       ) AS cmd
FROM vw_lonaqn_getincludelist
WHERE SiteCode REGEXP '^[A-Za-z0-9]+$';
