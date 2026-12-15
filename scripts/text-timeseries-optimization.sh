#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output text-timeseries-optimization "$@")
exec "$OCEAN_PYTHON" historical_versions/02_file_compression/text_compression/code/run_timeseries_optimization_experiment.py \
    --output-dir "$output" "$@"
