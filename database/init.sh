#!/usr/bin/bash
# Create the complete schema on a fresh database. Safe to re-run.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_mysql_helpers.sh
. "${SCRIPT_DIR}/_mysql_helpers.sh"

for file in \
  tables.sql \
  procs.sql \
  constraints.sql \
  species.sql \
  localauthority.sql \
  views.sql \
  views_capture.sql \
  views_summary.sql
do
  run_sql_file "${file}"
done

echo "INFO: Schema ready in database ${DBNAME}."
