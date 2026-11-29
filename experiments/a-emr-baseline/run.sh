#!/usr/bin/env bash
# Entrypoint run by scripts/run-experiment.sh (the same file in every experiment folder).
# The runner and its settings come from config.json, pinned by the manifest's
# config-sha256 argument.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd -P)"
exec python3 -I -B "$here/../lib/run.py" "$here/config.json" "$@"
