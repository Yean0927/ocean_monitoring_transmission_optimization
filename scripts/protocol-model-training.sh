#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output protocol-model-training "$@")
exec "$OCEAN_PYTHON" 01_adaptive_protocol_selection/ml_scripts/train-lightweight-protocol-selector.py \
    --max-rows 12000 --seed 42 --test-ratio 0.25 --output-dir "$output" "$@"
