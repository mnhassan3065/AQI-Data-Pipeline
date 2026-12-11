#!/usr/bin/env bash
# Quick Breathe API smoke test. Reads credentials from .env / the environment.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

: "${BREATHE_API_KEY:?Set BREATHE_API_KEY in .env or the environment}"
: "${BREATHE_URL_ROOT:?Set BREATHE_URL_ROOT in .env or the environment}"

url_root="${BREATHE_URL_ROOT%/}"
mkdir -p tmp

curl --fail --silent --show-error --max-time 30 --retry 3 --retry-delay 1 \
  -X GET "${url_root}/ListSensors" \
  -H "Content-Type: application/json" \
  -H "X-API-KEY: ${BREATHE_API_KEY}" \
  -o tmp/listsensors.raw.json

curl --fail --silent --show-error --max-time 30 --retry 3 --retry-delay 1 \
  -X GET "${url_root}/SensorData" \
  -H "Content-Type: application/json" \
  -H "X-API-KEY: ${BREATHE_API_KEY}" \
  -o tmp/sensordata.raw.json

echo "INFO: Responses written to tmp/listsensors.raw.json and tmp/sensordata.raw.json"
