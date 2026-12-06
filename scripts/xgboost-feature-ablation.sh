#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output xgboost-feature-ablation "$@")
exec "$OCEAN_PYTHON" 04_ablation_experiments/xgboost_features/run.py ablate \
    --split anchor --output-dir "$output" "$@"
