#!/usr/bin/bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

if [ -f "${PROJECT_ROOT}/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "${PROJECT_ROOT}/.env"
  set +a
fi

DBSCRIPT="${PROJECT_ROOT}/database/getLonAQNAllSiteCodesDailyCMDs.sql"
SHSCRIPT="${PROJECT_ROOT}/catch/getLonAQNAllSiteCodesDaily.sh"
DBNAME="${MYSQL_DATABASE:-airquality}"
MYSQL_HOSTNAME="${MYSQL_HOST:-localhost}"
MYSQL_PORTNUM="${MYSQL_PORT:-3306}"
MYSQL_USERNAME="${MYSQL_USER:-project}"

if [ -n "${MYSQL_PASSWORD:-}" ]; then
  export MYSQL_PWD="${MYSQL_PASSWORD}"
fi

echo "INFO: Building daily LonAQN fetch script..."

{
  echo "#!/usr/bin/bash"
  echo "set -euo pipefail"
  echo 'PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"'
  echo 'cd "${PROJECT_ROOT}"'
  mysql \
    --host="${MYSQL_HOSTNAME}" \
    --port="${MYSQL_PORTNUM}" \
    --user="${MYSQL_USERNAME}" \
    --batch \
    --skip-column-names \
    "${DBNAME}" < "${DBSCRIPT}"
} > "${SHSCRIPT}"

chmod 750 "${SHSCRIPT}"

echo "INFO: Done: ${SHSCRIPT}"
