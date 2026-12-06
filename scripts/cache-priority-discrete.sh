#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output cache-priority-discrete "$@")
exec "$OCEAN_PYTHON" 03_cache_mechanism/priority_experiments/code/cache_priority_simulation.py \
    --output-dir "$output" "$@"
