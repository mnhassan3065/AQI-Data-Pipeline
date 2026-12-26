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

DBNAME="${MYSQL_DATABASE:-airquality}"
MYSQL_HOSTNAME="${MYSQL_HOST:-server3}"
MYSQL_PORTNUM="${MYSQL_PORT:-3306}"
MYSQL_USERNAME="${MYSQL_USER:-mysqlbackup}"
BACKUP_DIR="${PROJECT_ROOT}/dbbackup"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUTFILE="${BACKUP_DIR}/${DBNAME}_${STAMP}.sql.gz"

if [ -n "${MYSQL_PASSWORD:-}" ]; then
  export MYSQL_PWD="${MYSQL_PASSWORD}"
fi

umask 077
mkdir -p "${BACKUP_DIR}"

mysqldump \
  --host="${MYSQL_HOSTNAME}" \
  --port="${MYSQL_PORTNUM}" \
  --user="${MYSQL_USERNAME}" \
  --ssl-ca=/var/lib/mysql/ca.pem \
  --ssl-cert=/var/lib/mysql/client-cert.pem \
  --ssl-key=/var/lib/mysql/client-key.pem \
  --single-transaction \
  --quick \
  --routines \
  --triggers \
  --no-tablespaces \
  "${DBNAME}" | gzip > "${OUTFILE}"

find "${BACKUP_DIR}" -name "${DBNAME}_*.sql.gz" -mtime +14 -delete

echo "INFO: Backup written to ${OUTFILE}"
