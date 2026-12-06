#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/_common.bash"

runner=05_Case_Study/run_resource_experiment.py
for arg in "$@"; do
    case "$arg" in
        -h|--help) exec "$OCEAN_PYTHON" "$runner" --help ;;
    esac
done

export OCEAN_CASE_RUN_DIR=${OCEAN_CASE_RUN_DIR:-$(experiment_output case-resource-sensitivity)}
for arg in "$@"; do
    if [[ $arg == --calibration-only ]]; then
        exec "$OCEAN_PYTHON" "$runner" "$@"
    fi
done

"$OCEAN_PYTHON" 05_Case_Study/build_resource_simulator.py
exec "$OCEAN_PYTHON" "$runner" "$@"
