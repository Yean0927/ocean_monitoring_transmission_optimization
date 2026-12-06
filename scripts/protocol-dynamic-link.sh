#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output protocol-dynamic-link "$@")
exec "$OCEAN_PYTHON" 01_adaptive_protocol_selection/protocol_scripts/dynamic-link-adaptive-protocol.py \
    --scenario-mode progressive-bad-recover --traffic-mode random-interval --output-dir "$output" "$@"
