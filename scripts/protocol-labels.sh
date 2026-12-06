#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output protocol-labels "$@")
exec "$OCEAN_PYTHON" 01_adaptive_protocol_selection/protocol_scripts/build-protocol-labels.py \
    --output "$output/real-anchor-labels-random-interval.csv" "$@"
