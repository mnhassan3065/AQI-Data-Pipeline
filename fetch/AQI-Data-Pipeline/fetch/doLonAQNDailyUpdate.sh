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

echo "INFO: Daily LAQN update starting..."

"${PROJECT_ROOT}/${TGTSCRIPTPATH}/getLonAQNAllSiteCodesDailyCMDs.sh"
"${PROJECT_ROOT}/${TGTSCRIPTPATH}/getLonAQNAllSiteCodesDaily.sh"

echo "INFO: Refreshing derived tables and views..."
"${PROJECT_ROOT}/database/post_load.sh"

echo "INFO: Backing up the database..."
"${PROJECT_ROOT}/database/backup.sh"

echo "INFO: Daily update complete."
