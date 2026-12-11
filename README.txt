AQI Data Pipeline : London air quality data pipeline
====================================================

Collects air quality data from Breathe London and the London Air Quality
Network (LAQN), stores it in MySQL, and displays it through a small Flask
web app with tables, maps, charts and PDF reports.

The project is split into three folders:

  catch/      data acquisition from the Breathe and LAQN APIs
  database/   MySQL schema, views, migrations, backups
  web/        Flask web app, charts, maps and PDF reports

Developed on Debian 12 with Python 3.11+ and MySQL 8.0.

Run every command from the repository root, not from inside catch/,
database/ or web/.


1. Prerequisites
----------------

  sudo apt-get install python3 python3-venv python3-tk firefox-esr
  sudo apt-get install default-mysql-client mysql-server

The map reports use Folium/Selenium, which needs a browser. `firefox-esr`
is the browser used by the default Selenium configuration.


2. Setup
--------

  ./setup.sh

This creates the virtual environment, installs requirements.txt and
requirements-dev.txt, creates log/, pdf/, png/, backup/ and tmp/, and
creates .env from .env.example with mode 600.

Edit .env and set at least:

  BREATHE_API_KEY
  MYSQL_PASSWORD
  WEB_SECRET_KEY

.env is the single settings file used by the loaders, the web app and the
tests. project.ini is no longer read. Never commit .env.

Activate the environment before running Python directly:

  . venv/bin/activate


3. Create the database
----------------------

Create the database and the project MySQL user as root:

  sudo -E ./database/projectinitdb.sh

Then create the complete schema:

  ./database/init.sh

database/init.sh applies tables.sql, procs.sql, constraints.sql,
species.sql, localauthority.sql, views.sql, views_capture.sql and
views_summary.sql. It is safe to re-run.

If you prefer the mysql client directly:

  mysql "${MYSQL_DATABASE:-airquality}" < database/init.sql

For a database created before tables.sql included primary keys, run the
idempotent migration once:

  mysql "${MYSQL_DATABASE:-airquality}" < database/keys.sql


4. Load data
------------

The thin .sh wrappers reuse the existing virtual environment and do not
recreate it. They can be run from any directory.

  ./catch/lonaqn.sh
  ./catch/breathe.sh
  ./catch/breathe_sensordata.sh

Both Python loaders support a dry run:

  ./catch/breathe.sh --dry-run
  ./catch/breathe_sensordata.sh --dry-run

Fetch LAQN readings for one site and date range:

  ./catch/xmltojson.sh -s MY1 -a 01-01-2026 -b 31-01-2026

Daily LAQN update (builds the site command list, fetches data, refreshes
derived tables/views, and writes a backup):

  ./catch/doLonAQNDailyUpdate.sh

After the first load, refresh derived tables and views:

  ./database/post_load.sh

post_load.sh runs species.sql, localauthority.sql, union_networks.sql and
the view definitions. It is safe to re-run.


5. Run the web app
------------------

  ./web/project-bottle.sh

Open http://127.0.0.1:8080

The app reads the database at startup, so the schema must exist first.

Authentication and security:

  * With the default FLASK_HOST=127.0.0.1 and no WEB_USERNAME/WEB_PASSWORD,
    the app allows local anonymous access. This is intended for local use.
  * If FLASK_HOST is anything other than 127.0.0.1, localhost or ::1, both
    WEB_USERNAME and WEB_PASSWORD are required or the app refuses to start.
  * State-changing requests require a per-session CSRF token.
  * FLASK_DEBUG is rejected on non-local addresses.
  * Put the app behind a TLS reverse proxy if it is reachable over a network.
    HTTP Basic auth without TLS does not protect credentials on the wire.
  * File downloads are restricted to pdf/, png/ and log/ with the expected
    extension. jTable sorting is restricted to real column names.

Set WEB_SECRET_KEY to a long random value so CSRF sessions survive a
restart. If it is empty, a random per-process key is generated.


6. Tests and linting
--------------------

  . venv/bin/activate
  python -m pytest -q
  ruff check .

The test suite covers configuration, Breathe response validation and
snapshot replacement, shared timestamp/site-code validation, the web
security helpers, and SQL escaping. It does not need a live database.

CI (.github/workflows/ci.yml) runs compileall, ruff, pytest, pip-audit and
a secret pattern scan.


7. Docker Compose
-----------------

Docker Compose requires these values in .env:

  MYSQL_ROOT_PASSWORD
  MYSQL_PASSWORD
  WEB_USERNAME
  WEB_PASSWORD
  WEB_SECRET_KEY

Start MySQL, initialise the schema, and start the API:

  docker compose up --build

The API is published on 127.0.0.1:8080 only.

Run the Breathe pipeline once:

  docker compose --profile pipeline run --rm pipeline

Run other loaders by overriding the command, for example:

  docker compose --profile pipeline run --rm pipeline python catch/lonaqn.py
  docker compose --profile pipeline run --rm pipeline python catch/breathe_sensordata.py

Refresh derived tables/views after loading:

  docker compose run --rm db-init bash /database/post_load.sh

The db-init service is idempotent. It is safe to run again after the
container stack has been recreated.


8. Database helpers
-------------------

  database/init.sh          Create/upgrade the complete schema (idempotent)
  database/post_load.sh     Refresh data-dependent tables and views
  database/keys.sql         Add primary keys to an older database
  database/backup.sh        Consistent mysqldump backup, keeps 14 days
  database/init.sql         mysql-client version of the fresh schema bootstrap
  database/post_load.sql    mysql-client version of the post-load refresh

Backups are written to backup/ with mode 600. They are gitignored.


9. API smoke tests
------------------

  ./catch/curltest-breathe.sh
  ./catch/curltest-lonaqn.sh

Responses are written to tmp/ and are gitignored. The scripts use bounded
timeouts and retries and never disable TLS verification.


10. Troubleshooting
-------------------

  * Check log/ for rotating loader and web logs.
  * If mysql prompts for a password, use ~/.my.cnf or set MYSQL_PWD in the
    environment. Avoid putting passwords in command arguments.
  * If the web app exits immediately, check FLASK_HOST and the WEB_* values.
  * If a report fails to build a map, check that firefox-esr and selenium
    are installed and that the browser driver can start.
  * If a loader reports missing settings, copy .env.example to .env and
    fill in the missing values.


11. Repository layout
---------------------

  config.py                 Shared .env-backed configuration
  wrapper.common            Shared venv launcher helpers
  setup.sh                  One-command local setup
  catch/                    Breathe/LAQN loaders and shell wrappers
  database/                 SQL schema, views, migrations, backups
  web/                      Flask app, reports, charts and static pages
  tests/                    Pytest suite
  pyproject.toml            Ruff and pytest configuration
  .github/workflows/ci.yml  CI pipeline

Static HTML uses jQuery 3.7.1. Older duplicate jQuery copies were removed.
