USE airquality;

-- Maps Breathe pollutant names onto the LAQN names in lonaqn_species
CREATE TABLE IF NOT EXISTS breathe_species_map (
    BreatheSpecies VARCHAR(255) NOT NULL,
    Species        VARCHAR(255) NOT NULL,
    PRIMARY KEY (BreatheSpecies),
    CONSTRAINT fk_map_species FOREIGN KEY (Species) REFERENCES lonaqn_species (Species)
);

INSERT IGNORE INTO breathe_species_map (BreatheSpecies, Species) VALUES
  ('NO2',  'Nitrogen Dioxide'),
  ('PM25', 'PM2.5 Particulate');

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
