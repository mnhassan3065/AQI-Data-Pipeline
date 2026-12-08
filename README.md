AQI Data Pipeline

London air quality data pipeline

Process:

Collects air quality data from Breathe London and the London Air Quality Network (LAQN), 
stores it in a MySQL database and shows it through a small web server

It is assumed that python3 is installed alongside a working mysql-server instance.
Developed on Debian 12 (Python 3.11, MySQL 8.0).

The project is split into three parts:

catch: Getting the data from the APIs.
database: Storing the data in MySQL.
web: Showing the data in the browser

Always run commands from the main project folder (AQI-Data-Pipeline), not from inside catch, database or web.

The scripts look for project.ini, .env and log/ in the main folder.

Setup:

Create the Python virtual environment and install the packages:
    python3 -m venv venv
    . venv/bin/activate
    pip install -r requirements.txt

Switch the venv on before running any .py file: 
    . venv/bin/activate

Create the settings files: 
    cp .env.example .env 
    chmod 600 .env

Edit .env and project.ini : 
    database user,
    password and database name,
    Breathe API key.

The user, password and database must be the same in both files.

Create the database user and database (asks for the sudo password, then the MySQL root password):
    sudo -E ./database/projectinitdb.sh

Create the tables, procedure and views (asks for the project user's password):
    mysql -u project -p airquality < database/tables.sql 
    mysql -u project -p airquality < database/procs.sql
    Run views.sql only after catch/lonaqn.py and catch/xmltojson.py have run once (the views need the LAQN tables):
    mysql -u project -p airquality < database/views.sql

Main folder:

    .env.example:Template for .env. Copy to .env and fill in. (.env is gitignored)

project.ini:Settings for the loaders:
    [MYSQLDB] CONNSTR,
    [Breathe] URLROOT and APIKEY,
    [LonAQN] URLROOT,
    DEFGROUPNAME and DEFFORMAT. (gitignored)

config.py: Reads the settings from .env. Used by the web server and the tests.
requirements.txt: Python packages needed to run the project.
requirements-dev.txt: Extra packages for testing (pytest, ruff, pip-audit).
setup.sh: Creates the venv, installs the packages and creates .env from the template.
sensordata-mapping.ods: Spreadsheet of the Breathe sensor fields and how they map to the table columns.

Dockerfile, docker-compose.yml: (Optional). Run MySQL and the web server in containers.

catch folder: (getting the data)

breathe.py: Fetches the list of Breathe London sensor sites (ListSensors) and loads it into (breathe_staging). Logging output to log/breathe.log.
breathe.sh: Wrapper to launch breathe.py in the venv.
(breathe_sensordata.py): Fetches the latest hour of (Breathe London readings) (SensorData) and loads them into (breathe_sensordata_staging). Logging output to log/breathe.log.
(breathe_sensordata.sh): Wrapper to launch (breathe_sensordata.py) in the venv.
lonaqn.py: Fetches the list of LAQN monitoring sites in London and loads it into (lonaqn_staging). Logging output to log/breathe.log.
xmltojson.py: Fetches LAQN readings for one site and loads them into (lonaqn_sensordata_staging).
Requires a site code.
With only a site code it fetches yesterday's data; it can also take a start and end date (DD-MM-YYYY).
Requires lonaqn-transform.xslt.
Logging output to log/lonaqn.log.

lonaqn-transform.xslt: XSL Transformation to flatten the LAQN "Wide" XML data, adding the pollutant name and unit to each reading. Used by xmltojson.py.

curltest.sh: Quick check that the Breathe API key works. Writes listsensors.raw.json.
curltest-breathe.sh: Example curl requests to fetch Breathe sites / sensor data.
curltest-lonaqn.sh: Example curl requests to fetch LAQN sites / sensor data.

database folder: storing the data

projectinitdb.sh: Run as root (sudo -E). Creates the MySQL user and database using the values in .env. 
Safe to run again: it also resets the user's password to the one in .env.

projectinitdb.sql: Template used by projectinitdb.sh. The user, password and database are filled in from .env, so no password is stored in this file.
render_sql.py: Fills in the projectinitdb.sql template safely. Used by projectinitdb.sh.
tables.sql: Creates (lonaqn_excluded_sitecodes) : LAQN sites to leave out of the daily download.
procs.sql: Creates the stored procedure (toggle_exclude_sitecode) : adds a site to the exclude list, or removes it if it is already there.

views.sql: Views used by the reports, web pages and daily download:
(vw_lonaqn_sitesensordatatb): LAQN sites joined with their readings 
(vw_lonaqn_activesites): LAQN sites that are open 
(vw_lonaqn_inactivesites): LAQN sites that are closed or never opened 
(vw_lonaqn_getexcludelisttb): Active sites with their exclude status 
(vw_lonaqn_getincludelist): Active sites that are not excluded (used for the daily download)
(vw_lonaqn_getactivesensorsnodata): Sites where every reading is empty

web folder: showing the data

project-bottle.py: Flask web server. Runs @ 'localhost:8080'. 
/listsensors: Breathe sensor list from the database as JSON 
/health: Checks the database connection 
Static files are in web/static and accessed via http://localhost:8080/static/<html file>

project-bottle.sh: Wrapper to launch project-bottle.py in the venv.

static folder: Static web content. HTML pages, plus CSS (static/css/) and JavaScript (static/js/).
index.html: Start page 
testtable.html: Table of Breathe sensor sites

Other folders:
log folder:All log files. (gitignored)
notes folder:Project diary (log.hassan): what was done each day, decisions and problems.
tests folder:Automatic tests: python3 -m pytest -q
venv folder: Python virtual environment. (gitignored)

How to run: . venv/bin/activate

python3 catch/breathe.py: Breathe sensor sites 
python3 catch/breathe_sensordata.py: Breathe readings (latest hour) 
python3 catch/lonaqn.py: LAQN sites 
python3 catch/xmltojson.py MY1: LAQN readings for site MY1, yesterday 
python3 catch/xmltojson.py MY1 01-11-2026 08-11-2026: LAQN readings for a date range

python3 web/project-bottle.py: Web server, then go to http://localhost:8080/static/index.html

mysql -u project -p airquality -e "SHOW TABLES;" : See what is in the database

Tables in the database (airquality)

(breathe_staging): Breathe London sensor sites
(breathe_sensordata_staging): Breathe London readings
(lonaqn_staging): LAQN monitoring sites
(lonaqn_sensordata_staging): LAQN readings
(lonaqn_excluded_sitecodes): LAQN sites left out of the daily download

Data sources and licences

Breathe London API: (https://www.breathelondon.org/developers Contains Breathe London data licensed under the Open Government Licence v3.0.).

London Air Quality Network API (Imperial College London, Environmental Research Group) : (https://api.erg.ic.ac.uk/AirQuality/help Licensed under the Open Government Licence.).

Further notes: 

Each run of a loader adds all rows again:no duplicate check yet. 
Run each loader once until fixed.
The loaders write the database connection string to the log files. 
Do not share the log files.
Little exception handling in the loaders:one bad API response stops the run.
Two settings files (.env and project.ini) must be kept the same.

Planned: one settings file.
The tests, CI workflow and Dockerfile still use the old file paths (before the catch / database / web folders). To be updated.

Todo:

catch : 
    lonaqn.sh, 
    xmltojson.sh (wrappers), 
    getLonAQNAllSiteCodesDailyCMDs.sh, 
    doLonAQNDailyUpdate.sh 
    (daily LAQN download for all active sites), 
    mgmt.py (update buttons), 
    cron schedule 

database : getLonAQNAllSiteCodesDailyCMDs.sql, 
    cleanuplonaqmsensordata.sql, 
    primary keys (no duplicates), 
    backups

web : 
    jTable pages, 
    Leaflet maps, 
    LAQN exclude-list page, 
    charts, 
    PDF reports, 
    templates

forecast: persistence, ARIMA, multiple linear regression, principal component regression, random forest, XGBoost (from February 2027)
