
-- Maps Breathe pollutant names onto the LAQN names in lonaqn_species
CREATE TABLE IF NOT EXISTS breathe_species_map (
    BreatheSpecies VARCHAR(255) NOT NULL,
    Species        VARCHAR(255) NOT NULL,
    PRIMARY KEY (BreatheSpecies),
    CONSTRAINT fk_map_species FOREIGN KEY (Species) REFERENCES lonaqn_species (Species)
);

-- Only add a mapping when the LAQN species exists, otherwise the foreign key
-- would fail on a database that has not loaded those pollutants yet.
INSERT IGNORE INTO breathe_species_map (BreatheSpecies, Species)
SELECT 'NO2', 'Nitrogen Dioxide'
WHERE EXISTS (SELECT 1 FROM lonaqn_species WHERE Species = 'Nitrogen Dioxide');

INSERT IGNORE INTO breathe_species_map (BreatheSpecies, Species)
SELECT 'PM25', 'PM2.5 Particulate'
WHERE EXISTS (SELECT 1 FROM lonaqn_species WHERE Species = 'PM2.5 Particulate');

-- All readings from both networks, same pollutant names and units
-- (Breathe NO2Index / PM25Index are index levels, not concentrations, so they have no mapping and drop out)
CREATE OR REPLACE VIEW vw_all_readings AS
SELECT 'LAQN' AS Network, r.SiteCode, r.Species,
       r.MeasurementDateGMT AS MeasuredAt, r.Data AS Value, p.Unit
FROM lonaqn_sensordata_staging r
JOIN lonaqn_species p ON p.Species = r.Species
UNION ALL
SELECT 'Breathe', b.SiteCode, m.Species,
       b.DateTime, b.ScaledValue, p.Unit
FROM breathe_sensordata_staging b
JOIN breathe_species_map m ON m.BreatheSpecies = b.Species
JOIN lonaqn_species p ON p.Species = m.Species;
