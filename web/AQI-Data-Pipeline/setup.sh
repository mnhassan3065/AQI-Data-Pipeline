#!/usr/bin/env bash
# One-command local setup: venv, pinned dependencies, .env template and runtime dirs.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${PROJECT_ROOT}"

if [ ! -f .env ]; then
  cp .env.example .env
  echo "INFO: Created .env from .env.example."
  echo "INFO: Edit .env and set BREATHE_API_KEY, MYSQL_PASSWORD and WEB_SECRET_KEY."
fi
chmod 600 .env

mkdir -p log pdf png backup tmp
chmod 700 backup

if [ ! -d venv ]; then
  echo "INFO: Creating Python virtual environment..."
  python3 -m venv venv
fi

# shellcheck disable=SC1091
. venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt -r requirements-dev.txt

echo "INFO: Setup complete."
echo "Next steps:"
echo "  1. sudo -E ./database/projectinitdb.sh"
echo "  2. ./database/init.sh"
echo "  3. ./catch/lonaqn.sh"
echo "  4. ./catch/breathe.sh"
echo "  5. ./catch/breathe_sensordata.sh"
echo "  6. ./database/post_load.sh"
echo "  7. ./catch/doLonAQNDailyUpdate.sh   # optional daily readings/views/backup"
echo "  8. ./web/project-bottle.sh"
