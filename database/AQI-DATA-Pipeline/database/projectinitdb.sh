#!/usr/bin/env bash
# Initialise the local MySQL database using credentials from .env / environment.
set -euo pipefail

if [ "${EUID}" -ne 0 ]; then
  echo "ERROR: This script must be run as root (use sudo -E)." >&2
  exit 1
fi

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

if [ ! -f "${PROJECT_ROOT}/.env" ]; then
  echo "ERROR: ${PROJECT_ROOT}/.env is missing." >&2
  echo "Copy .env.example to .env and fill it in." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1091
. "${PROJECT_ROOT}/.env"
set +a

: "${MYSQL_USER:?Set MYSQL_USER in .env or the environment}"
: "${MYSQL_PASSWORD:?Set MYSQL_PASSWORD in .env or the environment}"
: "${MYSQL_DATABASE:?Set MYSQL_DATABASE in .env or the environment}"

INITDBSCRIPT="${PROJECT_ROOT}/database/sql/projectinitdb.sql"
DBNAME="${MYSQL_DATABASE}"

echo "INFO: Creating database/user ${DBNAME} / ${MYSQL_USER}"
echo "INFO: Using script: ${INITDBSCRIPT}"
echo "INFO: mysql will prompt for the MySQL root password."

# Render with escaped SQL literals so the password never appears in the shell
# command line or in a repository file.
python3 "${PROJECT_ROOT}/database/render_sql.py" "${INITDBSCRIPT}" | mysql -u root -p

# Create users
echo "INFO: Creating database users..."
mysql -u root -p < sql/create_grant.users.sql

# Sort out SSH
OLDPWD=`pwd`
cd ssl
./setupmysqlservercerts.sh

cd $OLDPWD
mysql -u root -p < sql/reloadtls.sql

#echo "INFO: Database user and database created."
#echo "Next: mysql ${DBNAME} < database/init.sql"

echo "INFO: Installing the crontab..."
cat ./crontab.txt | envsubst '$PWD' > crontab.cron
crontab ./crontab.cron

echo "INFO: Done."

