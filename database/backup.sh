#!/bin/bash
# Daily backup of the airquality database, keeps the last 14 days
cd "$(dirname "$0")/.."
mkdir -p backup
mysqldump --no-tablespaces airquality | gzip > backup/airquality_$(date +%Y%m%d).sql.gz
find backup -name 'airquality_*.sql.gz' -mtime +14 -delete
