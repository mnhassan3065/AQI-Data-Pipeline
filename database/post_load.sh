#!/usr/bin/bash
# Refresh data-dependent tables/views after the first load and after daily updates.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_mysql_helpers.sh
. "${SCRIPT_DIR}/_mysql_helpers.sh"

for file in \
  species.sql \
  localauthority.sql \
  union_networks.sql \
  views.sql \
  views_capture.sql \
  views_summary.sql
do
  run_sql_file "${file}"
done

echo "INFO: Derived tables and views refreshed in database ${DBNAME}."
