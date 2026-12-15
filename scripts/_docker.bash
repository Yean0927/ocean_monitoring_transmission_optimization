run_weak_cpu() {
    local profile=$1 cores=$2 quota=$3 memory=$4 script=$5
    shift 5
    local data_dir output
    local -a options=(--rm --pull=never)

    if ! command -v docker >/dev/null; then
        printf '%s\n' '请先安装并启动 Docker。镜像构建命令见 scripts/README.md。' >&2
        return 1
    fi
    if [[ $profile != host ]]; then
        options+=(--cpuset-cpus "${OCEAN_CPUSET:-0-$((cores - 1))}"
            --cpu-period 100000 --cpu-quota "$quota" --memory "$memory")
    fi
    if [[ $profile == 4C-0.2V-2GB || $profile == 4C-0.4V-2GB ]]; then
        options+=(--memory-swap "$memory")
    fi
    data_dir=$(cd -- "${OCEAN_DATA_DIR:-$OCEAN_ROOT/data}" && pwd -P)
    mkdir -p "$OCEAN_ROOT/runs"
    output=$(experiment_output "weak-cpu-$script-$profile" "$@")

    # Relative arguments such as runs/custom are resolved in /ocean.
    exec docker run "${options[@]}" \
        --user "$(id -u):$(id -g)" --workdir /ocean \
        --volume "$OCEAN_ROOT:/ocean:ro" \
        --volume "$data_dir:/ocean/data:ro" \
        --volume "$OCEAN_ROOT/runs:/ocean/runs:rw" \
        "${OCEAN_DOCKER_IMAGE:-ocean-weak-cpu:local}" \
        python "02_file_compression/weak_cpu_docker/code/run_${script}_compression_experiment.py" \
        --output-dir "/ocean/runs/${output##*/}" "$@"
}
