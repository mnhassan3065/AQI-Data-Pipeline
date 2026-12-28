#!/usr/bin/bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../wrapper.common
. "${PROJECT_ROOT}/wrapper.common"

usage() {
  echo "Usage: $0 [-h|-i] [-n] -s SITECODE [-d | -a DD-MM-YYYY -b DD-MM-YYYY]"
  echo "h: Show this message"
  echo "i: Initialize/update the Python virtual environment"
  echo "n: Dry run (fetch and validate without writing to the database)"
  echo "s: Site Code"
  echo "a: Start Date (DD-MM-YYYY)"
  echo "b: End Date (DD-MM-YYYY)"
  echo "d: Fetch yesterday's data"
  exit 0
}

SELDAILY=0
DRYRUN=0
SITECODE=""
STARTDATE=""
ENDDATE=""

while getopts "hidns:a:b:" flag; do
  case "${flag}" in
    i) initVenv ;;
    h) usage ;;
    n) DRYRUN=1 ;;
    d) SELDAILY=1 ;;
    a) STARTDATE="${OPTARG}" ;;
    b) ENDDATE="${OPTARG}" ;;
    s) SITECODE="${OPTARG}" ;;
    *) usage ;;
  esac
done

if [ -z "${SITECODE}" ]; then
  echo "ERROR: Sitecode not specified." >&2
  usage
fi

activateVenv
cd "${PROJECT_ROOT}"

PYTHON_ARGS=()
if [ "${SELDAILY}" -eq 1 ]; then
  PYTHON_ARGS=("${SITECODE}")
else
  if [ -z "${STARTDATE}" ]; then
    echo "ERROR: Start date not specified." >&2
    usage
  fi
  if [ -z "${ENDDATE}" ]; then
    echo "ERROR: End date not specified." >&2
    usage
  fi
  PYTHON_ARGS=("${SITECODE}" "${STARTDATE}" "${ENDDATE}")
fi

if [ "${DRYRUN}" -eq 1 ]; then
  PYTHON_ARGS+=(--dry-run)
fi

set -a
. ${TGTSCRIPTPATH}/../xmltojsonSvr/xmltojsonSvr.config
set +a

python3 ${TGTSCRIPTPATH}/xmltojson.py "${PYTHON_ARGS[@]}"
