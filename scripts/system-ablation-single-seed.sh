#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output system-ablation-single-seed "$@")
exec "$OCEAN_PYTHON" 04_ablation_experiments/system_20260928/run_experiment.py \
    --seed 31 --output "$output" "$@"
