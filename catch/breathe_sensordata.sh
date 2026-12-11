#!/usr/bin/bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=../wrapper.common
. "${PROJECT_ROOT}/wrapper.common"

setPythonScript
checkOpts "$@"
launchPythonScript
