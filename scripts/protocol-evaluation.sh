#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output protocol-evaluation "$@")
exec "$OCEAN_PYTHON" 01_adaptive_protocol_selection/protocol_scripts/run-all-protocol-evaluations.py \
    --scenarios rtt-80:80,rtt-150:150 \
    --capacities 0.2,0.3,0.5,0.75,1,1.5,2,3,4,5 \
    --losses 0.002,0.005,0.01,0.02,0.04,0.06,0.08,0.12,0.16,0.2 \
    --traffic-mode random-interval \
    --packet-size-ranges 128:512,256:1024,512:1448,1024:2048,1448:4096 \
    --send-interval-ranges 1:5,5:20,20:80,80:200 \
    --file-size-mb 0.2 --duration 1 --no-plot \
    --output-dir "$output" "$@"
