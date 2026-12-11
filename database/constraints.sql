-- Foreign keys. The information_schema check makes this file safe to re-run.
DROP PROCEDURE IF EXISTS aqi_add_fk_if_missing;
DELIMITER //
CREATE PROCEDURE aqi_add_fk_if_missing(
    IN p_table VARCHAR(64),
    IN p_constraint VARCHAR(64),
    IN p_sql TEXT
)
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.table_constraints
        WHERE constraint_schema = DATABASE()
          AND table_name = p_table
          AND constraint_name = p_constraint
    ) THEN
        SET @aqi_sql = p_sql;
        PREPARE aqi_stmt FROM @aqi_sql;
        EXECUTE aqi_stmt;
        DEALLOCATE PREPARE aqi_stmt;
    END IF;
END //
DELIMITER ;

-- Every reading must belong to a known site
CALL aqi_add_fk_if_missing(
    'lonaqn_sensordata_staging',
    'fk_reading_site',
    'ALTER TABLE lonaqn_sensordata_staging
       ADD CONSTRAINT fk_reading_site
       FOREIGN KEY (SiteCode) REFERENCES lonaqn_staging (SiteCode)
       ON UPDATE CASCADE ON DELETE RESTRICT'
);

-- Only a known site can be excluded; removing a site removes its exclusion
CALL aqi_add_fk_if_missing(
    'lonaqn_excluded_sitecodes',
    'fk_excluded_site',
    'ALTER TABLE lonaqn_excluded_sitecodes
       ADD CONSTRAINT fk_excluded_site
       FOREIGN KEY (SiteCode) REFERENCES lonaqn_staging (SiteCode)
       ON UPDATE CASCADE ON DELETE CASCADE'
);

DROP PROCEDURE IF EXISTS aqi_add_fk_if_missing;
