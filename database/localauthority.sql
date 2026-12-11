
-- One row per borough: each name stored once (removes the transitive dependency in lonaqn_staging)
CREATE TABLE IF NOT EXISTS lonaqn_localauthority (
    LocalAuthorityCode INT          NOT NULL,
    LocalAuthorityName VARCHAR(255) NOT NULL,
    PRIMARY KEY (LocalAuthorityCode)
);

-- Fill from the sites; INSERT IGNORE only adds new boroughs
INSERT IGNORE INTO lonaqn_localauthority (LocalAuthorityCode, LocalAuthorityName)
SELECT DISTINCT LocalAuthorityCode, LocalAuthorityName
FROM lonaqn_staging
WHERE LocalAuthorityCode IS NOT NULL
  AND LocalAuthorityName IS NOT NULL;
