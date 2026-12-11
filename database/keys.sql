
-- Migration for databases created before tables.sql included primary keys.
-- tables.sql now creates the keys directly, so a fresh install does not need
-- this file. The checks make it safe to re-run on an existing database.
-- If a table already contains duplicates, the ALTER will fail; remove the
-- duplicates first.

DROP PROCEDURE IF EXISTS aqi_add_pk_if_missing;
DROP PROCEDURE IF EXISTS aqi_add_index_if_missing;

DELIMITER //

CREATE PROCEDURE aqi_add_pk_if_missing(
    IN p_table VARCHAR(64),
    IN p_columns VARCHAR(255)
)
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.statistics
        WHERE table_schema = DATABASE()
          AND table_name = p_table
          AND index_name = 'PRIMARY'
    ) THEN
        SET @aqi_sql = CONCAT(
            'ALTER TABLE `', p_table, '` ADD PRIMARY KEY (', p_columns, ')'
        );
        PREPARE aqi_stmt FROM @aqi_sql;
        EXECUTE aqi_stmt;
        DEALLOCATE PREPARE aqi_stmt;
    END IF;
END //

CREATE PROCEDURE aqi_add_index_if_missing(
    IN p_table VARCHAR(64),
    IN p_index VARCHAR(64),
    IN p_columns VARCHAR(255)
)
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.statistics
        WHERE table_schema = DATABASE()
          AND table_name = p_table
          AND index_name = p_index
    ) THEN
        SET @aqi_sql = CONCAT(
            'CREATE INDEX `', p_index, '` ON `', p_table, '` (', p_columns, ')'
        );
        PREPARE aqi_stmt FROM @aqi_sql;
        EXECUTE aqi_stmt;
        DEALLOCATE PREPARE aqi_stmt;
    END IF;
END //

DELIMITER ;

CALL aqi_add_pk_if_missing('lonaqn_staging', 'SiteCode');
CALL aqi_add_pk_if_missing(
    'lonaqn_sensordata_staging',
    'SiteCode, Species, MeasurementDateGMT'
);
CALL aqi_add_pk_if_missing(
    'breathe_sensordata_staging',
    'SiteCode, Species, `DateTime`'
);
CALL aqi_add_pk_if_missing('breathe_staging', 'InstallationCode');
CALL aqi_add_index_if_missing(
    'lonaqn_sensordata_staging',
    'ix_species_date',
    'Species, MeasurementDateGMT'
);

DROP PROCEDURE IF EXISTS aqi_add_pk_if_missing;
DROP PROCEDURE IF EXISTS aqi_add_index_if_missing;
