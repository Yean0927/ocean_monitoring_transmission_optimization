#!/usr/bin/env python3
#
# SPDX-License-Identifier: GPL-2.0-only
#
# Unified runner for reliable transport experiments in this ns-3-dev tree and
# the external ns-3.32 QUIC experiment.

import argparse
import csv
import os
import re
import subprocess
from pathlib import Path



def find_ns3_root():
    configured = os.environ.get("NS3_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    candidates = [Path.cwd().resolve(), *Path(__file__).resolve().parents]
    for candidate in candidates:
        if (candidate / "ns3").exists() and (candidate / "scratch").exists():
            return candidate
    return Path.cwd().resolve()


ROOT = find_ns3_root()
DEFAULT_QUIC_ROOT = Path(os.environ.get("NS3_QUIC_ROOT", str(Path.home() / "ns-allinone-3.32/ns-3.32")))
QUIC_ROOT = DEFAULT_QUIC_ROOT
TCP_EXP = ROOT / "build" / "scratch" / "ns3-dev-tcp-exp-default"
TCP_SOURCE = ROOT / "scratch" / "tcp-exp.cc"
QUIC_EXP = QUIC_ROOT / "build" / "contrib" / "quic" / "examples" / "ns3.32-quic-variants-comparison-bulksend-debug"
QUIC_RANDOM_EXP = QUIC_ROOT / "build" / "contrib" / "quic" / "examples" / "ns3.32-quic-variants-comparison-random-interval-debug"

THROUGHPUT_RE = re.compile(r"averageThroughput=([0-9.]+) Mbit/s")

SCENARIOS = {
    "rtt-80": 80.0,
    "rtt-150": 150.0,
}

TCP_TYPES = {
    "TCP_CUBIC": "ns3::TcpCubic",
    "TCP_BBR": "ns3::TcpBbr",
}


def configure_quic_root(path):
    global QUIC_ROOT, QUIC_EXP, QUIC_RANDOM_EXP
    QUIC_ROOT = Path(path).expanduser().resolve()
    QUIC_EXP = (
        QUIC_ROOT
        / "build"
        / "contrib"
        / "quic"
        / "examples"
        / "ns3.32-quic-variants-comparison-bulksend-debug"
    )
    QUIC_RANDOM_EXP = (
        QUIC_ROOT
        / "build"
        / "contrib"
        / "quic"
        / "examples"
        / "ns3.32-quic-variants-comparison-random-interval-debug"
    )


def parse_list(value, cast):
    return [cast(item.strip()) for item in value.split(",") if item.strip()]


def parse_interval_ranges(value):
    ranges = []
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError(
                "Send interval ranges must use min_ms:max_ms format, "
                f"for example 1:10. Got: {item}"
            )
        low, high = [float(part.strip()) for part in item.split(":", 1)]
        if low <= 0 or high <= 0 or high < low:
            raise ValueError(f"Invalid send interval range: {item}")
        ranges.append((low, high))
    if not ranges:
        raise ValueError("At least one send interval range is required.")
    return ranges


def parse_packet_size_ranges(value, fixed_packet_size):
    if not value:
        return [(fixed_packet_size, fixed_packet_size)]
    ranges = []
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError(
                "Packet size ranges must use min_bytes:max_bytes format, "
                f"for example 256:1024. Got: {item}"
            )
        low, high = [int(part.strip()) for part in item.split(":", 1)]
        if low <= 0 or high <= 0 or high < low:
            raise ValueError(f"Invalid packet size range: {item}")
        ranges.append((low, high))
    if not ranges:
        raise ValueError("At least one packet size range is required.")
    return ranges


def parse_scenarios(value):
    scenarios = {}
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError(
                "Scenario entries must use name:rtt_ms format, "
                f"for example rtt-100:100. Got: {item}"
            )
        name, rtt = item.split(":", 1)
        name = name.strip()
        if not name:
            raise ValueError(f"Scenario name cannot be empty in entry: {item}")
        scenarios[name] = float(rtt.strip())
    if not scenarios:
        raise ValueError("At least one scenario must be provided.")
    return scenarios


def run_command(cmd, cwd, timeout):
    completed = subprocess.run(
        cmd,
        cwd=cwd,
        check=True,
        text=True,
        capture_output=True,
        timeout=timeout,
    )
    return completed.stdout


def parse_throughput(output):
    match = THROUGHPUT_RE.search(output)
    if not match:
        raise RuntimeError(f"Cannot parse throughput from output:\n{output}")
    return float(match.group(1))


def build_ns3_dev():
    if not TCP_EXP.exists() or TCP_SOURCE.stat().st_mtime > TCP_EXP.stat().st_mtime:
        run_command(["./ns3", "build", "tcp-exp"], ROOT, timeout=300)


def build_quic():
    if not QUIC_ROOT.exists():
        raise FileNotFoundError(f"QUIC ns-3.32 directory not found: {QUIC_ROOT}")
    if not QUIC_EXP.exists() or not QUIC_RANDOM_EXP.exists():
        run_command(
            ["/usr/bin/python3", "./waf", "configure", "--enable-examples", "--disable-python", "--disable-werror"],
            QUIC_ROOT,
            timeout=120,
        )
        run_command(["/usr/bin/python3", "./waf", "build"], QUIC_ROOT, timeout=600)


def run_tcp(protocol,
            rtt_ms,
            capacity_mbps,
            loss_rate,
            duration,
            traffic_mode,
            min_interval_ms,
            max_interval_ms,
            min_packet_size,
            max_packet_size,
            file_size_mb):
    bottleneck_delay_ms = rtt_ms / 2.0
    stop_time = 1.0 + duration
    max_application_bytes = int(file_size_mb * 1_000_000) if file_size_mb > 0 else 0
    args = [
        f"--tcpType={TCP_TYPES[protocol]}",
        "--accessDelay=0ms",
        "--egressDelay=0ms",
        f"--bottleneckRate={capacity_mbps:g}Mbps",
        f"--bottleneckDelay={bottleneck_delay_ms:.6f}ms",
        f"--bottleneckLoss={loss_rate:g}",
        f"--trafficMode={traffic_mode}",
        f"--segmentSize={max_packet_size}",
        f"--minPacketSize={min_packet_size}",
        f"--maxPacketSize={max_packet_size}",
        f"--minSendIntervalMs={min_interval_ms:g}",
        f"--maxSendIntervalMs={max_interval_ms:g}",
        f"--maxApplicationBytes={max_application_bytes}",
        f"--stopTime={stop_time:g}",
    ]
    output = run_command([str(TCP_EXP)] + args, ROOT, timeout=max(90, int(duration * 12)))
    command = f"cd {ROOT} && {' '.join([str(TCP_EXP)] + args)}"
    return parse_throughput(output), command


def run_quic(rtt_ms,
             capacity_mbps,
             loss_rate,
             duration,
             traffic_mode,
             min_interval_ms,
             max_interval_ms,
             min_packet_size,
             max_packet_size,
             file_size_mb):
    one_way_delay_ms = rtt_ms / 2.0
    if traffic_mode == "random-interval":
        executable = QUIC_RANDOM_EXP
        args = [
            "--transport_prot=QuicBbr",
            f"--bandwidth={capacity_mbps:g}Mbps",
            f"--delay={one_way_delay_ms:.6f}ms",
            "--access_delay=0ms",
            f"--error_p={loss_rate:g}",
            f"--data={file_size_mb:g}",
            f"--duration={duration:g}",
            f"--minPacketSize={min_packet_size}",
            f"--maxPacketSize={max_packet_size}",
            f"--minSendIntervalMs={min_interval_ms:g}",
            f"--maxSendIntervalMs={max_interval_ms:g}",
        ]
    else:
        executable = QUIC_EXP
        args = [
            "--transport_prot=QuicBbr",
            f"--bandwidth={capacity_mbps:g}Mbps",
            f"--delay={one_way_delay_ms:.6f}ms",
            "--access_delay=0ms",
            f"--error_p={loss_rate:g}",
            f"--data={file_size_mb:g}",
            f"--duration={duration:g}",
        ]
    output = run_command(
        [str(executable)] + args,
        QUIC_ROOT,
        timeout=max(120, int(duration * 30)),
    )
    command = f"cd {QUIC_ROOT} && {' '.join([str(executable)] + args)}"
    return parse_throughput(output), command


def write_csv(path, rows):
    fieldnames = [
        "scenario",
        "protocol",
        "rtt_ms",
        "capacity_mbps",
        "packet_loss_rate",
        "traffic_mode",
        "packet_size_bytes",
        "packet_size_min",
        "packet_size_max",
        "packet_size_mean",
        "min_send_interval_ms",
        "max_send_interval_ms",
        "mean_send_interval_ms",
        "offered_load_mbps",
        "file_size_mb",
        "estimated_file_transfer_time_s",
        "duration_s",
        "throughput_mbps",
        "status",
        "command",
    ]
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_summary(path, rows):
    with path.open("w") as stream:
        stream.write("# Combined Experiment Summary\n\n")
        stream.write("See protocol-evaluation-results.csv for the individual commands.\n\n")
        for row in rows:
            throughput = row["throughput_mbps"]
            if throughput == "":
                throughput = "failed"
            else:
                throughput = f"{throughput:.6f} Mbit/s"
            stream.write(
                f"- {row['scenario']} {row['protocol']}: "
                f"RTT={row['rtt_ms']:.3f} ms, "
                f"capacity={row['capacity_mbps']:g} Mbps, "
                f"loss={row['packet_loss_rate']:g}, "
                f"traffic={row['traffic_mode']}, "
                f"packetSize={row['packet_size_min']:g}-{row['packet_size_max']:g} bytes, "
                f"sendInterval={row['min_send_interval_ms']:g}-{row['max_send_interval_ms']:g} ms, "
                f"fileSize={row['file_size_mb']:g} MB, "
                f"estimatedFileTime={row['estimated_file_transfer_time_s'] if row['estimated_file_transfer_time_s'] != '' else 'n/a'} s, "
                f"throughput={throughput}\n"
            )




def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--capacities", default="0.2,0.3,0.5,0.75,1,1.5,2,3,4,5")
    parser.add_argument("--losses", default="0.002,0.005,0.01,0.02,0.04,0.06,0.08,0.12,0.16,0.2")
    parser.add_argument(
        "--traffic-mode",
        choices=["bulk", "random-interval"],
        default="random-interval",
    )
    parser.add_argument(
        "--send-interval-ranges",
        default="1:5,5:20,20:80,80:200",
        help="Comma-separated min_ms:max_ms ranges, for example 1:5,5:20,20:80",
    )
    parser.add_argument("--packet-size", type=int, default=1448)
    parser.add_argument(
        "--packet-size-ranges",
        default="128:512,256:1024,512:1448,1024:2048,1448:4096",
        help=(
            "Comma-separated min_bytes:max_bytes ranges for true random packet sizes "
            "in TCP random-interval mode, for example 256:1024,512:1448. "
            "If empty, --packet-size is used as a fixed size."
        ),
    )
    parser.add_argument(
        "--file-size-mb",
        type=float,
        default=0.0,
        help=(
            "Fixed file size used to estimate file transfer time. "
            "Also passed to TCP maxApplicationBytes and QUIC --data when > 0."
        ),
    )
    parser.add_argument(
        "--scenarios",
        default="",
        help=(
            "Comma-separated scenario list in name:rtt_ms format. "
            "Defaults to RTTs of 80 and 150 ms."
        ),
    )
    parser.add_argument("--duration", type=float, default=2.0)
    parser.add_argument("--output-dir", default="scratch/protocol-evaluation-results")
    parser.add_argument(
        "--quic-root",
        default=str(DEFAULT_QUIC_ROOT),
        help="Path to the external ns-3.32 QUIC tree. Can also be set with NS3_QUIC_ROOT.",
    )
    parser.add_argument("--skip-quic", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    configure_quic_root(args.quic_root)

    capacities = parse_list(args.capacities, float)
    losses = parse_list(args.losses, float)
    losses = sorted(set(round(loss, 6) for loss in losses))
    interval_ranges = parse_interval_ranges(args.send_interval_ranges)
    packet_size_ranges = parse_packet_size_ranges(args.packet_size_ranges, args.packet_size)
    scenarios = parse_scenarios(args.scenarios) if args.scenarios else SCENARIOS
    output_dir = ROOT / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Building ns-3-dev TCP programs...")
    build_ns3_dev()

    if not args.skip_quic:
        print("Building external ns-3.32 QUIC program...")
        build_quic()

    rows = []
    for scenario, rtt_ms in scenarios.items():
        for capacity in capacities:
            for loss in losses:
                for min_interval_ms, max_interval_ms in interval_ranges:
                    for min_packet_size, max_packet_size in packet_size_ranges:
                        mean_interval_ms = (min_interval_ms + max_interval_ms) / 2.0
                        mean_packet_size = (min_packet_size + max_packet_size) / 2.0
                        offered_load_mbps = (
                            mean_packet_size * 8.0 / (mean_interval_ms / 1000.0) / 1_000_000.0
                        )
                        jobs = [
                            (
                                "TCP_CUBIC",
                                lambda rtt=rtt_ms,
                                cap=capacity,
                                ls=loss,
                                low=min_interval_ms,
                                high=max_interval_ms,
                                p_low=min_packet_size,
                                p_high=max_packet_size: run_tcp(
                                    "TCP_CUBIC",
                                    rtt,
                                    cap,
                                    ls,
                                    args.duration,
                                    args.traffic_mode,
                                    low,
                                    high,
                                    p_low,
                                    p_high,
                                    args.file_size_mb,
                                ),
                            ),
                            (
                                "TCP_BBR",
                                lambda rtt=rtt_ms,
                                cap=capacity,
                                ls=loss,
                                low=min_interval_ms,
                                high=max_interval_ms,
                                p_low=min_packet_size,
                                p_high=max_packet_size: run_tcp(
                                    "TCP_BBR",
                                    rtt,
                                    cap,
                                    ls,
                                    args.duration,
                                    args.traffic_mode,
                                    low,
                                    high,
                                    p_low,
                                    p_high,
                                    args.file_size_mb,
                                ),
                            )
                        ]
                        if not args.skip_quic:
                            jobs.append(
                                (
                                    "QUIC_BBR",
                                    lambda rtt=rtt_ms,
                                    cap=capacity,
                                    ls=loss,
                                    low=min_interval_ms,
                                    high=max_interval_ms,
                                    p_low=min_packet_size,
                                    p_high=max_packet_size: run_quic(
                                        rtt,
                                        cap,
                                        ls,
                                        args.duration,
                                        args.traffic_mode,
                                        low,
                                        high,
                                        p_low,
                                        p_high,
                                        args.file_size_mb,
                                    ),
                                )
                            )

                        for protocol, job in jobs:
                            row = {
                                "scenario": scenario,
                                "protocol": protocol,
                                "rtt_ms": rtt_ms,
                                "capacity_mbps": capacity,
                                "packet_loss_rate": loss,
                                "traffic_mode": args.traffic_mode,
                                "packet_size_bytes": int(round(mean_packet_size)),
                                "packet_size_min": min_packet_size,
                                "packet_size_max": max_packet_size,
                                "packet_size_mean": mean_packet_size,
                                "min_send_interval_ms": min_interval_ms,
                                "max_send_interval_ms": max_interval_ms,
                                "mean_send_interval_ms": mean_interval_ms,
                                "offered_load_mbps": offered_load_mbps,
                                "file_size_mb": args.file_size_mb,
                                "estimated_file_transfer_time_s": "",
                                "duration_s": args.duration,
                                "throughput_mbps": "",
                                "status": "ok",
                                "command": "",
                            }
                            try:
                                throughput, command = job()
                                row["throughput_mbps"] = throughput
                                if args.file_size_mb > 0 and throughput > 0:
                                    row["estimated_file_transfer_time_s"] = (
                                        args.file_size_mb * 8.0 / throughput
                                    )
                                row["command"] = command
                                if not args.quiet:
                                    print(
                                        f"{scenario} {protocol}: capacity={capacity:g} Mbps, "
                                        f"loss={loss:g}, packet={min_packet_size:g}-{max_packet_size:g} B, "
                                        f"interval={min_interval_ms:g}-{max_interval_ms:g} ms, "
                                        f"throughput={throughput:.6f} Mbit/s",
                                        flush=True,
                                    )
                            except Exception as exc:
                                row["status"] = f"failed: {exc}"
                                if not args.quiet:
                                    print(
                                        f"{scenario} {protocol}: capacity={capacity:g} Mbps, "
                                        f"loss={loss:g}, packet={min_packet_size:g}-{max_packet_size:g} B, "
                                        f"interval={min_interval_ms:g}-{max_interval_ms:g} ms, "
                                        f"failed: {exc}",
                                        flush=True,
                                    )
                            rows.append(row)

    write_csv(output_dir / "protocol-evaluation-results.csv", rows)
    write_summary(output_dir / "result-summary.md", rows)

    print(f"Results written to {output_dir}")


if __name__ == "__main__":
    main()
