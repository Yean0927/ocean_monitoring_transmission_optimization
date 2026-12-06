# Locate the repository even when the launcher is called from elsewhere.
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
OCEAN_ROOT=$PWD
OCEAN_PYTHON=${OCEAN_PYTHON:-python3}

experiment_output() {
    local name=$1 arg output
    shift
    for arg in "$@"; do
        case "$arg" in
            -h|--help|--output|--output=*|--output-dir|--output-dir=*|--csv-output|--csv-output=*|--verify-only|--aggregate-only)
                printf '%s\n' "$OCEAN_ROOT/runs/$name"
                return
                ;;
        esac
    done
    mkdir -p "$OCEAN_ROOT/runs"
    output=$(mktemp -d "$OCEAN_ROOT/runs/$name.XXXXXXXX")
    printf '本次结果目录 %s\n' "$output" >&2
    printf '%s\n' "$output"
}

run_image_experiment() {
    local suite=$1 output module=02_file_compression/image_compression
    shift
    if [[ ! -f "$module/code/run_experiment.py" && -f "$module/image_compression/code/run_experiment.py" ]]; then
        module=$module/image_compression
    fi
    if [[ ! -f "$module/code/run_experiment.py" ]]; then
        printf '找不到图片压缩实验包。请将包含 code/ 和 screenshots/ 的实验包放入 %s。\n' "$module" >&2
        return 1
    fi
    output=$(experiment_output "image-compression-$suite" "$@")
    exec "$OCEAN_PYTHON" "$module/code/run_experiment.py" --suite "$suite" --output "$output" "$@"
}
