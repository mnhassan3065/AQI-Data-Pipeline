#!/usr/bin/bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

if [ -f "${PROJECT_ROOT}/config.txt" ]; then
  set -a
  # shellcheck disable=SC1091
  . "${PROJECT_ROOT}/config.txt"
  set +a
fi

DBSCRIPT="${PROJECT_ROOT}/${TGTSCRIPTPATH}/sql/getLonAQNAllSiteCodesDailyCMDs.sql"
SHSCRIPT="${PROJECT_ROOT}/${TGTSCRIPTPATH}/getLonAQNAllSiteCodesDaily.sh"
DBNAME="${MYSQL_DATABASE:-airquality}"
MYSQL_HOSTNAME="${MYSQL_HOST:-localhost}"
MYSQL_PORTNUM="${MYSQL_PORT:-3306}"
MYSQL_USERNAME="${MYSQL_USER:-project}"

echo "INFO: Building daily LonAQN fetch script..."

{
  echo "#!/usr/bin/bash"
  echo "set -euo pipefail"
  echo 'PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"'
  echo 'cd "${PROJECT_ROOT}"'
  mysql -h "${MYSQL_HOSTNAME}" -u "${MYSQL_USERNAME}" -D "${DBNAME}" --ssl_ca=./mysql_ssl/ca.pem  --ssl_cert=./mysql_ssl/client-cert.pem  --ssl_key=./mysql_ssl/client-key.pem --batch --skip-column-names < "${DBSCRIPT}"
} > "${SHSCRIPT}"

chmod 750 "${SHSCRIPT}"

echo "INFO: Done: ${SHSCRIPT}"
