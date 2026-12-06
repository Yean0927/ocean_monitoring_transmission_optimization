#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output cache-capacity "$@")
exec "$OCEAN_PYTHON" 03_cache_mechanism/cache_capacity_experiments/code/fifo_cache_capacity_experiment.py \
    --step-mb 10 --max-mb 400 --output-dir "$output" "$@"
