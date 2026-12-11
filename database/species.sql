
-- One row per pollutant: Species -> Unit stored once
CREATE TABLE IF NOT EXISTS lonaqn_species (
    Species VARCHAR(255) NOT NULL,
    Unit    VARCHAR(255) NOT NULL,
    PRIMARY KEY (Species)
);

-- Fill from the readings; INSERT IGNORE only adds pollutants not already there.
-- NULL species/units would violate the NOT NULL columns in lonaqn_species.
INSERT IGNORE INTO lonaqn_species (Species, Unit)
SELECT DISTINCT Species, Unit
FROM lonaqn_sensordata_staging
WHERE Species IS NOT NULL AND Unit IS NOT NULL;

-- Consistency check: readings whose unit differs from the species table (should be empty)
CREATE OR REPLACE VIEW vw_lonaqn_unit_mismatch AS
SELECT s.SiteCode, s.Species, s.MeasurementDateGMT,
       s.Unit AS reading_unit, p.Unit AS species_unit
FROM lonaqn_sensordata_staging s
JOIN lonaqn_species p ON s.Species = p.Species
WHERE s.Unit <> p.Unit;
