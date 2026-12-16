#!/usr/bin/env python3
"""Run the seven-codec text experiment or summarize its saved measurements."""

import argparse
import math
import platform
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean
from tempfile import mkdtemp

CODE_DIR = Path(__file__).resolve().parent
DOCKER_CODE = CODE_DIR.parent.parent / "weak_cpu_docker" / "code"
sys.path.insert(0, str(DOCKER_CODE))

from text_codecs import (  # noqa: E402
    DEFAULT_BANDWIDTHS_MBPS,
    OCEAN_ROOT,
    build_end_to_end_rows,
    normalized_rows,
    parse_list,
    read_existing_csv,
    write_csv,
)


IMPLEMENTATIONS = {
    "lz4": "lz4.frame defaults on raw bytes",
    "zstd_3": "zstandard level 3 on raw bytes",
    "gzip": "Python gzip level 6 on raw bytes",
    "gorilla": "Gorilla timestamp and value encoding on parsed numeric series",
    "chimp": "Gorilla timestamps and Chimp-style windowed XOR on parsed numeric series",
    "parquet_zstd": "PyArrow Parquet with ZSTD on typed rows",
    "parquet_snappy": "PyArrow Parquet with Snappy on typed rows",
}
NUMERIC_BACKENDS = {
    "parsed_ts_logical_numeric_whole_file": "Python",
    "parsed_ts_logical_numeric_native_whole_file": "Rust",
}
AVERAGED_FIELDS = (
    "compression_ratio", "compression_time_ms", "decompression_time_ms",
    "T_transfer_ms", "T_direct_ms", "T_total_ms", "latency_reduction_pct",
)
OUTPUT_FIELDS = (
    "source_measurements", "cpu_limit", "dataset", "packet_size", "bandwidth_mbps",
    "algorithm", "implementation", "integrity_scope", "file_count", "file_aggregation",
    "expected_repeats", "measured_repeats",
    "valid_repeats", "status", "failure_details", *(f"mean_{field}" for field in AVERAGED_FIELDS),
    "latency_rank", "latency_reduction_rank",
)
LOG_DATASET = "D4_ocean_current_log"


def measurement_key(row):
    return row["cpu_limit"], row["dataset"], int(row["packet_size"]), row["algorithm"], int(row["repeat"])


def load_log_file_rows(path, rows):
    log_runs = {measurement_key(row): row for row in rows if row["dataset"] == LOG_DATASET}
    if not log_runs:
        return {}

    detail_path = path.with_name("log_file_compression_measurements.csv")
    details = defaultdict(list)
    for row in read_existing_csv(detail_path):
        details[measurement_key(row)].append(row)

    if not details:
        if any(int(row.get("compression_unit_count") or 1) > 1 for row in log_runs.values()):
            raise ValueError(f"Independent D4 measurements require {detail_path}")
        return {}

    if details.keys() != log_runs.keys():
        raise ValueError(f"D4 runs do not match between {path} and {detail_path}")
    for key, aggregate in log_runs.items():
        expected = sorted(aggregate["source_files"].split(";"))
        actual = sorted(row["source_files"] for row in details[key])
        if len(actual) != int(aggregate.get("compression_unit_count") or len(actual)):
            raise ValueError(f"D4 compression units do not match {detail_path} for {key}")
        if actual != expected or len(actual) != len(set(actual)):
            raise ValueError(f"Incomplete or duplicate D4 source files for {key} in {detail_path}")
    return details


def compare_measurements(path, bandwidths):
    source = path.relative_to(OCEAN_ROOT) if path.is_relative_to(OCEAN_ROOT) else path
    rows = read_existing_csv(path)
    if not rows:
        raise ValueError(f"No compression measurements in {path}")
    log_file_rows = load_log_file_rows(path, rows)

    scenarios = defaultdict(lambda: defaultdict(dict))
    for row in rows:
        if row["compression_scope"] != "whole_file" or row["algorithm"] not in IMPLEMENTATIONS:
            raise ValueError(f"Expected seven-codec whole-file measurements in {path}")
        scenario = (row["cpu_limit"], row["dataset"], int(row["packet_size"]))
        repeats = scenarios[scenario][row["algorithm"]]
        repeat = int(row["repeat"])
        if repeat in repeats:
            raise ValueError(f"Duplicate repeat {repeat} for {scenario}, {row['algorithm']} in {path}")
        repeats[repeat] = row

    for (profile, dataset, packet_size), algorithms in sorted(scenarios.items()):
        expected_repeats = len({repeat for measurements in algorithms.values() for repeat in measurements})
        source_files = {
            name for measurements in algorithms.values() for row in measurements.values()
            for name in row["source_files"].split(";") if name
        }
        independent_logs = dataset == LOG_DATASET and bool(log_file_rows)
        aggregation = "dataset"
        if dataset == LOG_DATASET:
            aggregation = "equal_files" if independent_logs else "aggregate"
        by_bandwidth = {bandwidth: [] for bandwidth in bandwidths}
        for algorithm, implementation in IMPLEMENTATIONS.items():
            measurements = list(algorithms.get(algorithm, {}).values())
            if independent_logs:
                individual_measurements = []
                for row in measurements:
                    files = log_file_rows[measurement_key(row)]
                    # An equal-file average uses a full set of files for every included repeat.
                    if ({file["source_files"] for file in files} == source_files
                            and all(file["status"] == "ok" and file["integrity"] == "pass" for file in files)):
                        individual_measurements.extend(files)
                valid_rows = build_end_to_end_rows(individual_measurements, bandwidths)
            else:
                valid_rows = build_end_to_end_rows(measurements, bandwidths)
            valid_by_bandwidth = defaultdict(list)
            for row in valid_rows:
                valid_by_bandwidth[row["bandwidth_mbps"]].append(row)

            scopes = sorted({row["integrity_scope"] for row in measurements if row["integrity_scope"]})
            backends = sorted({NUMERIC_BACKENDS[scope] for scope in scopes if scope in NUMERIC_BACKENDS})
            if backends:
                implementation = f"{implementation} ({', '.join(backends)})"
            failures = sorted({
                row["skip_reason"] or f"status={row['status']}, integrity={row['integrity']}"
                for row in measurements if row["status"] != "ok" or row["integrity"] != "pass"
            })
            for bandwidth in bandwidths:
                valid = valid_by_bandwidth[bandwidth]
                repeat_count = len({int(row["repeat"]) for row in valid})
                if repeat_count == expected_repeats:
                    status = "complete"
                elif valid:
                    status = "partial"
                else:
                    status = "failed" if measurements else "not_measured"
                averages = {}
                for field in AVERAGED_FIELDS:
                    values = [float(row[field]) for row in valid if row[field] != ""]
                    averages[f"mean_{field}"] = mean(values) if values else ""
                by_bandwidth[bandwidth].append({
                    "source_measurements": str(source),
                    "cpu_limit": profile,
                    "dataset": dataset,
                    "packet_size": packet_size,
                    "bandwidth_mbps": bandwidth,
                    "algorithm": algorithm,
                    "implementation": implementation,
                    "integrity_scope": "; ".join(scopes),
                    "file_count": len(source_files),
                    "file_aggregation": aggregation,
                    "expected_repeats": expected_repeats,
                    "measured_repeats": len(measurements),
                    "valid_repeats": repeat_count,
                    "status": status,
                    "failure_details": "; ".join(failures),
                    **averages,
                })

        for comparison in by_bandwidth.values():
            eligible = [row for row in comparison if row["status"] == "complete"]
            for field, sort_key in (
                ("latency_rank", lambda row: (row["mean_T_total_ms"], row["algorithm"])),
                ("latency_reduction_rank", lambda row: (-row["mean_latency_reduction_pct"], row["algorithm"])),
            ):
                for rank, row in enumerate(sorted(eligible, key=sort_key), start=1):
                    row[field] = rank
            yield from comparison


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--local", action="store_true", help="Measure on this host with the Docker experiment code.")
    source.add_argument("--profile", help="Run scripts/weak-cpu-text.sh with this Docker profile.")
    source.add_argument("--measurements", type=Path, nargs="+", help="Existing compression_measurements.csv files.")
    parser.add_argument("--datasets", help="Comma-separated dataset IDs for a new run.")
    parser.add_argument(
        "--d4-mode", choices=("per-file", "aggregate"),
        help="D4 logs: per-file for Table 4-3 (local default), aggregate for Table 4-7 (Docker default).",
    )
    parser.add_argument("--repeats", type=int, help="Repeats per compression unit and codec (default: 5).")
    parser.add_argument("--figures", action="store_true", help="Export report Figures 3 and 4 for one complete run.")
    parser.add_argument(
        "--bandwidths-mbps",
        default=",".join(f"{value:g}" for value in DEFAULT_BANDWIDTHS_MBPS),
        help="Comma-separated bandwidths in Mbps (default: %(default)s).",
    )
    parser.add_argument("--output-dir", type=Path, help="Report directory (default: a new directory under runs/).")
    args = parser.parse_args()

    try:
        bandwidths = list(dict.fromkeys(parse_list(args.bandwidths_mbps, float)))
        if not bandwidths or any(not math.isfinite(value) or value <= 0 for value in bandwidths):
            raise ValueError("--bandwidths-mbps must contain positive finite numbers")
        if args.repeats is not None and args.repeats < 1:
            raise ValueError("--repeats must be at least 1")
        if args.measurements and any(v is not None for v in (args.datasets, args.repeats, args.d4_mode)):
            raise ValueError("--datasets, --repeats and --d4-mode are for new measurements only")
        if args.figures and args.measurements and len(args.measurements) != 1:
            raise ValueError("--figures requires measurements from one run")

        runs = OCEAN_ROOT / "runs"
        output_dir = args.output_dir
        paths = args.measurements
        if args.profile is not None or output_dir is None:
            runs.mkdir(exist_ok=True)
            run_dir = Path(mkdtemp(prefix="text-seven-codecs.", dir=runs))
            output_dir = output_dir or run_dir
        if args.local or args.profile is not None:
            options = [
                "--packet-sizes", "4096",
                "--bandwidths-mbps", ",".join(str(bandwidth) for bandwidth in bandwidths),
                "--repeats", str(args.repeats or 5),
                "--numeric-codec-backend", "python",
                "--d4-mode", args.d4_mode or ("per-file" if args.local else "aggregate"),
            ]
            if args.datasets is not None:
                options.extend(["--datasets", args.datasets])
            if args.local:
                run_dir = output_dir.resolve()
                system = "macOS" if sys.platform == "darwin" else platform.system()
                command = [sys.executable, str(DOCKER_CODE / "run_whole_file_compression_experiment.py"),
                           "--output-dir", str(run_dir), "--cpu-limit-label", f"{system}-{platform.machine()}-unlimited"]
            else:
                command = [str(OCEAN_ROOT / "scripts" / "weak-cpu-text.sh"), args.profile,
                           "--output-dir", str(run_dir.relative_to(OCEAN_ROOT))]
            subprocess.run([*command, *options], check=True)
            paths = [run_dir / "compression_measurements.csv"]

        comparison = [row for path in paths for row in compare_measurements(path.resolve(), bandwidths)]
        output_path = output_dir / "docker_codec_comparison.csv"
        write_csv(output_path, normalized_rows(comparison), OUTPUT_FIELDS)
        winners = [row for row in comparison if row.get("latency_reduction_rank") == 1]
        write_csv(output_dir / "best_algorithm_by_mean.csv", normalized_rows(winners), OUTPUT_FIELDS)
        if args.figures:
            from plot_experiment import plot_report_figures

            plot_report_figures(comparison, output_dir / "figures")
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Compression measurement failed with exit code {error.returncode}.\n")
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(f"Comparison: {output_path.resolve()} ({len(comparison)} rows)")


if __name__ == "__main__":
    main()
