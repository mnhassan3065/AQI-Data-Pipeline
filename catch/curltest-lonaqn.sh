#!/usr/bin/env bash
# Quick LAQN API smoke test. Reads credentials from .env / the environment.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

: "${LONAQN_URL_ROOT:?Set LONAQN_URL_ROOT in .env or the environment}"

url_root="${LONAQN_URL_ROOT%/}"
start_date="$(date -d '3 days ago' +%d-%m-%Y)"
end_date="$(date +%d-%m-%Y)"
mkdir -p tmp

curl --fail --silent --show-error --max-time 30 --retry 3 --retry-delay 1 \
  -X GET "${url_root}/Information/MonitoringSites/GroupName=London/Json" \
  -H "Content-Type: application/json" \
  -o tmp/lonaqn-sites.raw.json

curl --fail --silent --show-error --max-time 60 --retry 3 --retry-delay 1 \
  -X GET "${url_root}/Data/Wide/Site/SiteCode=BQ7/StartDate=${start_date}/EndDate=${end_date}" \
  -o tmp/lonaqn-readings.raw.xml

echo "INFO: Responses written to tmp/lonaqn-sites.raw.json and tmp/lonaqn-readings.raw.xml"
