
-- Complete schema for a fresh database.
-- The loaders still call create_all(), but these definitions are the source
-- of truth and include the primary keys that prevent duplicate rows.

CREATE TABLE IF NOT EXISTS lonaqn_excluded_sitecodes (
    SiteCode VARCHAR(255) NOT NULL,
    PRIMARY KEY (SiteCode)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lonaqn_staging (
    LocalAuthorityCode INT,
    LocalAuthorityName VARCHAR(255),
    SiteCode           VARCHAR(255) NOT NULL,
    SiteName           VARCHAR(255),
    SiteType           VARCHAR(255),
    DateClosed         DATETIME,
    DateOpened         DATETIME,
    Latitude           FLOAT,
    Longitude          FLOAT,
    LatitudeWGS84      FLOAT,
    LongitudeWGS84     FLOAT,
    DisplayOffsetX     FLOAT,
    DisplayOffsetY     FLOAT,
    DataOwner          VARCHAR(255),
    DataManager        VARCHAR(255),
    SiteLink           VARCHAR(255),
    PRIMARY KEY (SiteCode)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lonaqn_sensordata_staging (
    Species            VARCHAR(255) NOT NULL,
    Unit               VARCHAR(255),
    SiteCode           VARCHAR(255) NOT NULL,
    MeasurementDateGMT DATETIME     NOT NULL,
    Data               FLOAT,
    PRIMARY KEY (SiteCode, Species, MeasurementDateGMT),
    KEY ix_species_date (Species, MeasurementDateGMT)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS breathe_staging (
    SiteCode               VARCHAR(255),
    SiteName               VARCHAR(255),
    DeviceCode             VARCHAR(255),
    InstallationCode       VARCHAR(255) NOT NULL,
    Facility               VARCHAR(255),
    Latitude               FLOAT,
    Longitude              FLOAT,
    Borough                VARCHAR(255),
    SiteClassification     VARCHAR(255),
    SensorHeightAboveGround FLOAT,
    DistanceToKerb         FLOAT,
    SponsorName            VARCHAR(255),
    SiteLocationType       VARCHAR(255),
    StartDate              DATETIME,
    EndDate                DATETIME,
    PowerTag               VARCHAR(255),
    SiteDescription        TEXT,
    SitePhotoURL           VARCHAR(255),
    SensorContract         VARCHAR(255),
    PRIMARY KEY (InstallationCode)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS breathe_sensordata_staging (
    Species            VARCHAR(255) NOT NULL,
    Source             VARCHAR(255),
    Units              VARCHAR(255),
    SiteCode           VARCHAR(255) NOT NULL,
    `DateTime`         DATETIME     NOT NULL,
    Duration           VARCHAR(255),
    ScaledValue        FLOAT,
    RatificationStatus VARCHAR(255),
    SensorContract     VARCHAR(255),
    PRIMARY KEY (SiteCode, Species, `DateTime`)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lonaqn_species (
    Species VARCHAR(255) NOT NULL,
    Unit    VARCHAR(255) NOT NULL,
    PRIMARY KEY (Species)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS lonaqn_localauthority (
    LocalAuthorityCode INT          NOT NULL,
    LocalAuthorityName VARCHAR(255) NOT NULL,
    PRIMARY KEY (LocalAuthorityCode)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS breathe_species_map (
    BreatheSpecies VARCHAR(255) NOT NULL,
    Species        VARCHAR(255) NOT NULL,
    PRIMARY KEY (BreatheSpecies),
    CONSTRAINT fk_map_species
        FOREIGN KEY (Species) REFERENCES lonaqn_species (Species)
) ENGINE=InnoDB;
