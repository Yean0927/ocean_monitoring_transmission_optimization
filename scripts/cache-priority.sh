#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output cache-priority "$@")
exec "$OCEAN_PYTHON" 03_cache_mechanism/priority_experiments/code/packet_level_cache_priority_experiment.py \
    --output-dir "$output" "$@"
