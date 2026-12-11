Data dictionary : airquality database
 
Database : airquality (MySQL 8.0, InnoDB). Checked against the live schema on 07-12-2026.
 
Purpose : Stores London air quality data from two sources, so it can be shown on web pages, summarised in reports and used to train forecasting models. London Air Quality Network (LAQN) : monitoring sites and hourly readings. Breathe London : low-cost sensor sites and readings.
 
Staging layer : Data is stored as the API supplies it, with keys added so it can be reloaded safely. Derived data (daily means, data capture) comes from views.
 
 
Rules and assumptions:
1 : A LAQN site is identified by its SiteCode.
2 : A LAQN site has at most one opening date and at most one closing date. No closing date means still open.
3 : A LAQN site measures one or more pollutants. Each pollutant is identified by its name (Species).
4 : Each pollutant is measured in exactly one unit (checked in the data).
5 : For a given site, pollutant and hour there is at most one reading.
6 : A reading may be missing (not yet published, or instrument off). Missing is stored as NULL, never as 0.
7 : A LAQN site may be excluded from the daily download, at most once.
8 : A Breathe site code may appear more than once in the site list (e.g. a new installation at the same site), so it is not unique in breathe_staging. A Breathe installation is identified by InstallationCode.
9 : For a given Breathe site, pollutant and time there is at most one reading.
10 : Each Breathe site has one sensor contract (checked in the data).
11 : Assumption : all times are GMT/UTC as supplied by the APIs.
12 : Assumption : a daily mean is only valid when at least 18 of 24 hours (75%) have a reading.
13 : Small negative LAQN values (312 readings on 08-12-2026, lowest -5.5, mostly Nitric Oxide and Sulphur Dioxide) are instrument noise near zero. Kept unchanged in staging, treated as 0 in daily means. Breathe has no negative values.
 
 
Tables (primary key in brackets, degree = columns, cardinality = rows on 07-12-2026):
 
lonaqn_staging (SiteCode) : LAQN sites. 16 columns, 258 rows.
 
lonaqn_sensordata_staging (SiteCode, Species, MeasurementDateGMT) : LAQN hourly readings. 5 columns, 34,362 rows. Weak entity : identified by its site plus Species and MeasurementDateGMT.
 
lonaqn_species (Species) : Pollutants, each unit stored once. 2 columns, 9 rows.
 
breathe_species_map (BreatheSpecies) : Maps Breathe pollutant names onto LAQN names. 2 columns, 2 rows.
 
lonaqn_localauthority (LocalAuthorityCode) : Boroughs, each name stored once. 2 columns, 33 rows.
 
lonaqn_excluded_sitecodes (SiteCode) : Sites left out of the daily download. 1 column, 3 rows.
 
breathe_staging (InstallationCode) : Breathe sensor sites. 19 columns, 329 rows. SiteCode is not unique (rule 8), but InstallationCode is.
 
breathe_sensordata_staging (SiteCode, Species, DateTime) : Breathe readings. 9 columns, 1,100 rows.
 
 
Relationships:
 
has readings : LAQN site 1 : N LAQN reading. A site has zero or many readings; every reading belongs to exactly one site. Identifying relationship of the weak entity.
 
measured as : Pollutant 1 : N LAQN reading. Every reading is of exactly one pollutant.
 
is located in : Local authority 1 : N LAQN site. A site is in at most one borough (LocalAuthorityCode may be NULL).
 
may be excluded : LAQN site 1 : 1 Excluded site. A site is excluded at most once; every exclusion refers to exactly one site.
 
maps to : Pollutant 1 : N Breathe pollutant name. NO2 -> Nitrogen Dioxide, PM25 -> PM2.5 Particulate.
 
has readings : Breathe site 1 : N Breathe reading.
 
 
Keys:
 
Candidate keys are the same as the primary keys above. There are no alternate keys. 
Composite keys : lonaqn_sensordata_staging, breathe_sensordata_staging. 
breathe_staging : InstallationCode is the candidate key; SiteCode is not unique (rule 8).
 
 
Integrity constraints:
 
Entity integrity : No primary key column accepts NULL. Holds for every table.
 
fk_reading_site : lonaqn_sensordata_staging.SiteCode -> lonaqn_staging.SiteCode. Enforced. ON DELETE RESTRICT, ON UPDATE CASCADE. Sites are always loaded before readings. Tested : a reading for an unknown site fails with error 1452.
 
fk_excluded_site : lonaqn_excluded_sitecodes.SiteCode -> lonaqn_staging.SiteCode. Enforced. ON DELETE CASCADE, ON UPDATE CASCADE.
 
fk_map_species : breathe_species_map.Species -> lonaqn_species.Species. Enforced.
 
Species : lonaqn_sensordata_staging.Species -> lonaqn_species.Species. Not enforced : lonaqn_species is filled from the readings, so a new pollutant would be rejected before it could be added. The daily update re-runs species.sql instead.
 
LocalAuthorityCode : lonaqn_staging -> lonaqn_localauthority. Not enforced : same reason as Species. Re-run localauthority.sql after lonaqn.py.
 
SiteCode : breathe_sensordata_staging -> breathe_staging. Not possible : breathe_staging.SiteCode is not a candidate key (rule 8).
 
Domain constraints : Data types and NOT NULL as listed below. No CHECK constraints. CHECK (Data >= 0) was rejected : 312 values are slightly negative (rule 13), and one such value would reject a whole site's download (one transaction per site).
 
Consistency check : Unit is stored in lonaqn_species and in every reading. vw_lonaqn_unit_mismatch lists any reading whose unit differs. Returns 0 rows.
 
 
Columns (type : NULL allowed : key : meaning):
 
lonaqn_staging : Source LAQN API Information/MonitoringSites/GroupName=London/Json. Loaded by catch/lonaqn.py (insert or update).
SiteCode : varchar(255) : NO : PK : LAQN site code, e.g. MY1
LocalAuthorityCode : int : YES : FK : Borough code
LocalAuthorityName : varchar(255) : YES : : Borough name
SiteName : varchar(255) : YES : : e.g. Westminster - Marylebone Road
SiteType : varchar(255) : YES : : e.g. Roadside, Kerbside, Urban Background, Suburban, Industrial
DateOpened : datetime : YES : : NULL = never opened (missing)
DateClosed : datetime : YES : : NULL = still open (not applicable)
Latitude : float : YES : : Decimal degrees
Longitude : float : YES : : Decimal degrees
LatitudeWGS84 : float : YES : : Y coordinate as supplied by the API (metres, not degrees, despite the name)
LongitudeWGS84 : float : YES : : X coordinate as supplied by the API (metres, not degrees, despite the name)
DisplayOffsetX : float : YES : : Map label offset, as supplied by the API
DisplayOffsetY : float : YES : : Map label offset, as supplied by the API
DataOwner : varchar(255) : YES : : Organisation owning the data
DataManager : varchar(255) : YES : : Organisation managing the data
SiteLink : varchar(255) : YES : : URL of the site page
 
lonaqn_sensordata_staging : Source LAQN API Data/Wide/Site/... (XML), flattened by catch/lonaqn-transform.xslt. Loaded by catch/xmltojson.py (insert or update, one transaction per site). Index ix_species_date (Species, MeasurementDateGMT).
SiteCode : varchar(255) : NO : PK, FK : Site that took the reading
Species : varchar(255) : NO : PK, FK : One of the 9 pollutants in lonaqn_species
MeasurementDateGMT : datetime : NO : PK : Start of the hour, GMT
Unit : varchar(255) : YES : : ug/m3 or mg/m3 (copy of lonaqn_species.Unit)
Data : float : YES : : Hourly value. NULL = missing. Small negative values possible (rule 13)
 
lonaqn_species : Built from the readings by database/species.sql.
Species : varchar(255) : NO : PK : Benzene, Carbon Monoxide, Nitric Oxide, Nitrogen Dioxide, Oxides of Nitrogen, Ozone, PM10 Particulate, PM2.5 Particulate, Sulphur Dioxide
Unit : varchar(255) : NO : : ug/m3 (mg/m3 for Carbon Monoxide)
 
lonaqn_localauthority : Built from the sites by database/localauthority.sql.
LocalAuthorityCode : int : NO : PK : 33 London local authorities
LocalAuthorityName : varchar(255) : NO : : e.g. Barnet, Camden
 
breathe_species_map : Created by database/union_networks.sql. Breathe NO2Index and PM25Index are DAQI index levels, not concentrations, so they are not mapped.
BreatheSpecies : varchar(255) : NO : PK : NO2, PM25
Species : varchar(255) : NO : FK : The same pollutant's LAQN name
 
lonaqn_excluded_sitecodes : Changed by procedure toggle_exclude_sitecode (web page longaqnExclusions.html).
SiteCode : varchar(255) : NO : PK, FK : Site left out of the daily download
 
breathe_staging : Source Breathe London API ListSensors. Loaded by catch/breathe.py as an atomic snapshot replace.
SiteCode : varchar(255) : YES : : e.g. BL0034 (not unique)
SiteName : varchar(255) : YES : : Site name
DeviceCode : varchar(255) : YES : : Sensor device code
InstallationCode : varchar(255) : NO : PK : Unique installation code
Facility : varchar(255) : YES : : Facility hosting the sensor, e.g. a school
Latitude : float : YES : : Decimal degrees
Longitude : float : YES : : Decimal degrees
Borough : varchar(255) : YES : : London borough
SiteClassification : varchar(255) : YES : : e.g. Roadside, Urban Background
SensorHeightAboveGround : float : YES : : Metres
DistanceToKerb : float : YES : : Metres
SponsorName : varchar(255) : YES : : Sponsor of the sensor
SiteLocationType : varchar(255) : YES : : e.g. Street, School, Hospital
StartDate : datetime : YES : : Sensor start date
EndDate : datetime : YES : : NULL = still active (not applicable)
PowerTag : varchar(255) : YES : : e.g. Solar, Mains
SiteDescription : text : YES : : Free-text description
SitePhotoURL : varchar(255) : YES : : URL of the site photo
SensorContract : varchar(255) : YES : : e.g. Imperial, Vodafone
 
breathe_sensordata_staging : Source Breathe London API SensorData. Loaded by catch/breathe_sensordata.py (insert or update).
SiteCode : varchar(255) : NO : PK : Site that took the reading
Species : varchar(255) : NO : PK : Pollutant
DateTime : datetime : NO : PK : Time of the reading, UTC
Source : varchar(255) : YES : : As supplied by the API
Units : varchar(255) : YES : : Unit of measurement
Duration : varchar(255) : YES : : Averaging period, as supplied by the API
ScaledValue : float : YES : : Reading. 0 is a real value; NULL = missing
RatificationStatus : varchar(255) : YES : : Whether the value has been checked (ratified)
SensorContract : varchar(255) : YES : : Copy of the site's sensor contract
 
 
Functional dependencies and normal forms ("checked" = tested against the stored data on 07-12-2026):
 
lonaqn_staging : SiteCode -> all others; LocalAuthorityCode -> LocalAuthorityName (checked). 2NF. Transitive dependency, so not 3NF. Kept as supplied by the API.
 
lonaqn_sensordata_staging : (SiteCode, Species, MeasurementDateGMT) -> Data, Unit; Species -> Unit (checked). 1NF. Unit depends on part of the key (partial dependency), so not 2NF. Kept on purpose and checked by vw_lonaqn_unit_mismatch.
 
lonaqn_species : Species -> Unit. BCNF.
 
lonaqn_localauthority : LocalAuthorityCode -> LocalAuthorityName. BCNF.
 
lonaqn_excluded_sitecodes : key only. BCNF.
 
breathe_species_map : BreatheSpecies -> Species. BCNF.
 
breathe_staging : InstallationCode -> all others; SiteCode is not unique (rule 8). BCNF on InstallationCode.
 
breathe_sensordata_staging : (SiteCode, Species, DateTime) -> all others; Species -> Units (checked); SiteCode -> SensorContract (checked). 1NF. Partial dependencies, so not 2NF. Kept as supplied by the API.
 
 
Views (store no data, worked out each time they are queried):
 
views.sql:
vw_lonaqn_sitesensordatatb : Sites joined with their readings (paged web table).
vw_lonaqn_activesites : Open sites : DateClosed IS NULL and DateOpened IS NOT NULL.
vw_lonaqn_inactivesites : Closed or never-opened sites.
vw_lonaqn_getexcludelisttb : Active sites with their exclusion status (LEFT OUTER JOIN, NULL = not excluded).
vw_lonaqn_getincludelist : Active sites not excluded (NOT EXISTS). Drives the daily download.
vw_lonaqn_getactivesensorsnodata : Active sites where every reading is NULL (GROUP BY SiteCode HAVING COUNT(Data) = 0).
 
views_capture.sql:
vw_lonaqn_daily_capture : Per site, pollutant and day : hours_with_data, capture_pct (of 24 hours), daily_mean (negative values counted as 0, rule 13), hours_negative.
vw_lonaqn_daily_valid : Days with at least 18 hours (rule 12).
 
views_summary.sql:
vw_lonaqn_daily_minmax : daily_min, daily_max, daily_mean for valid days.
vw_lonaqn_no2_hourly_band : DAQI band per hour for NO2 (CASE) : Low <= 200, Moderate <= 400, High <= 600, Very high above.
vw_lonaqn_pm_daily_band : DAQI band per valid day (CASE) : PM2.5 Low <= 35, Moderate <= 53, High <= 70. PM10 Low <= 50, Moderate <= 75, High <= 100. Ozone and SO2 not banded : DAQI uses an 8-hour running mean and a 15-minute mean, and only hourly data is stored.
vw_lonaqn_no2_exceedances : Hours with NO2 above 200 per site (none on 08-12-2026).
vw_lonaqn_sites_all_forecast_species : Sites with data for all of NO2, PM10, PM2.5 and Ozone (relational division). 4 sites.
 
union_networks.sql:
vw_all_readings : LAQN and Breathe readings together (UNION ALL), with a Network column and common pollutant names and units.
 
species.sql:
vw_lonaqn_unit_mismatch : Readings breaking rule 4. Should be empty.
 
 
Stored procedure:
 
toggle_exclude_sitecode(SiteCode) : procs.sql : If the site is already excluded it is removed, otherwise it is added (rule 7). An unknown site is rejected by fk_excluded_site (error 1452). Replaces an older version that renamed the row to 'DELETE' before deleting it, which the foreign key rejected.
 
