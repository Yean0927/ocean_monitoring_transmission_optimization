#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

output=$(experiment_output cache-link-profile "$@")
exec "$OCEAN_PYTHON" 03_cache_mechanism/link_conditions/code/link_profile.py \
    --seed 31 --step-min 0.5 --csv-output "$output/dynamic-link-fluctuation.csv" "$@"
