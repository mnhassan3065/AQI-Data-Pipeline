#!/usr/bin/bash
# Shared MySQL helpers for database/init.sh and database/post_load.sh.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ -f "${PROJECT_ROOT}/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "${PROJECT_ROOT}/.env"
  set +a
fi

DBNAME="${MYSQL_DATABASE:-airquality}"
MYSQL_HOSTNAME="${MYSQL_HOST:-localhost}"
MYSQL_PORTNUM="${MYSQL_PORT:-3306}"
MYSQL_USERNAME="${MYSQL_USER:-project}"

if [ -n "${MYSQL_PASSWORD:-}" ]; then
  export MYSQL_PWD="${MYSQL_PASSWORD}"
fi

run_sql_file() {
  local file="${SCRIPT_DIR}/$1"
  if [ ! -f "${file}" ]; then
    echo "ERROR: SQL file not found: ${file}" >&2
    exit 1
  fi
  echo "INFO: Applying ${1}"
  mysql \
    --host="${MYSQL_HOSTNAME}" \
    --port="${MYSQL_PORTNUM}" \
    --user="${MYSQL_USERNAME}" \
    "${DBNAME}" < "${file}"
}
