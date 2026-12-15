#!/usr/bin/env python3
#
# SPDX-License-Identifier: GPL-2.0-only
#
# Test the seven ocean compression methods on extracted video-frame images.

from __future__ import annotations

import argparse
import csv
import gzip
import io
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRATCH_ROOT = ROOT.parent
LOCAL_PACKAGES = ROOT / "08_algorithm_docs" / "python-packages"
EXTENDED_SCRIPTS = SCRATCH_ROOT / "ns3-simulation-ocean-upload" / "ocean_compression_experiments" / "scripts"
if LOCAL_PACKAGES.exists():
    sys.path.insert(0, str(LOCAL_PACKAGES))
if EXTENDED_SCRIPTS.exists():
    sys.path.insert(0, str(EXTENDED_SCRIPTS))

os.environ.setdefault("MPLCONFIGDIR", "/tmp/ns3-final-submission-matplotlib")

import lz4.frame
import matplotlib.pyplot as plt
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import zstandard as zstd

from run_edge_compression_experiment import decode_values_chimp, decode_values_gorilla
from run_edge_compression_experiment import encode_values_chimp, encode_values_gorilla


METHODS = ["lz4", "zstd_3", "gzip", "gorilla", "chimp", "parquet_zstd", "parquet_snappy"]
DISPLAY = {
    "lz4": "LZ4",
    "zstd_3": "ZSTD-3",
    "gzip": "Gzip",
    "gorilla": "Gorilla",
    "chimp": "Chimp",
    "parquet_zstd": "Parquet+ZSTD",
    "parquet_snappy": "Parquet+Snappy",
    "direct": "Direct",
}
COLORS = {
    "lz4": "#0070B8",
    "zstd_3": "#00B3B0",
    "gzip": "#334155",
    "gorilla": "#4EA660",
    "chimp": "#8BC34A",
    "parquet_zstd": "#79CAFB",
    "parquet_snappy": "#C2D0EA",
    "direct": "#94A3B8",
}


def gzip_compress(data: bytes) -> bytes:
    try:
        return gzip.compress(data, compresslevel=6, mtime=0)
    except TypeError:
        return gzip.compress(data, compresslevel=6)


def bytes_to_u32_values(data: bytes) -> tuple[list[float], int]:
    padding = (-len(data)) % 4
    padded = data + (b"\x00" * padding)
    values = [float(int.from_bytes(padded[index : index + 4], "big")) for index in range(0, len(padded), 4)]
    return values, padding


def u32_values_to_bytes(values: list[float], padding: int) -> bytes:
    restored = bytearray()
    for value in values:
        restored.extend(int(value).to_bytes(4, "big"))
    if padding:
        del restored[-padding:]
    return bytes(restored)


def encode_numeric_png_bytes(data: bytes, method: str) -> bytes:
    values, padding = bytes_to_u32_values(data)
    if method == "gorilla":
        encoded_values = encode_values_gorilla(values)
    elif method == "chimp":
        encoded_values = encode_values_chimp(values)
    else:
        raise ValueError(method)
    header = f"PNG_NUM1,{method},{len(values)},{padding}\n".encode("ascii")
    return header + encoded_values


def decode_numeric_png_bytes(compressed: bytes) -> bytes:
    meta, payload = compressed.split(b"\n", 1)
    _, codec, count, pad = meta.decode("ascii").split(",")
    count_i = int(count)
    pad_i = int(pad)
    if codec == "gorilla":
        restored_values = decode_values_gorilla(payload, count_i)
    elif codec == "chimp":
        restored_values = decode_values_chimp(payload, count_i)
    else:
        raise ValueError(codec)
    return u32_values_to_bytes(restored_values, pad_i)


def encode_parquet_png_bytes(data: bytes, compression: str) -> bytes:
    chunk_size = 4096
    rows = [
        {"chunk_id": index // chunk_size, "payload": data[index : index + chunk_size]}
        for index in range(0, len(data), chunk_size)
    ]
    table = pa.Table.from_pylist(rows if rows else [{"chunk_id": 0, "payload": b""}])
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression=compression)
    return buffer.getvalue()


def decode_parquet_png_bytes(compressed: bytes) -> bytes:
    restored_rows = pq.read_table(io.BytesIO(compressed)).to_pylist()
    return b"".join(row["payload"] for row in restored_rows)


def benchmark(data: bytes, method: str) -> dict:
    start = time.perf_counter()
    if method == "lz4":
        compressed = lz4.frame.compress(data, compression_level=0)
        after_compress = time.perf_counter()
        restored = lz4.frame.decompress(compressed)
        ok = restored == data
        scope = "byte_exact"
        input_object = "raw_png_bytes"
    elif method == "zstd_3":
        compressor = zstd.ZstdCompressor(level=3)
        decompressor = zstd.ZstdDecompressor()
        compressed = compressor.compress(data)
        after_compress = time.perf_counter()
        restored = decompressor.decompress(compressed)
        ok = restored == data
        scope = "byte_exact"
        input_object = "raw_png_bytes"
    elif method == "gzip":
        compressed = gzip_compress(data)
        after_compress = time.perf_counter()
        restored = gzip.decompress(compressed)
        ok = restored == data
        scope = "byte_exact"
        input_object = "raw_png_bytes"
    elif method in {"gorilla", "chimp"}:
        compressed = encode_numeric_png_bytes(data, method)
        after_compress = time.perf_counter()
        restored = decode_numeric_png_bytes(compressed)
        ok = restored == data
        scope = "byte_exact_via_u32_numeric_stream"
        input_object = "png_bytes_as_u32_numeric_stream"
    elif method == "parquet_zstd":
        compressed = encode_parquet_png_bytes(data, "zstd")
        after_compress = time.perf_counter()
        restored = decode_parquet_png_bytes(compressed)
        ok = restored == data
        scope = "byte_exact_table_chunks"
        input_object = "png_bytes_as_parquet_binary_chunks"
    elif method == "parquet_snappy":
        compressed = encode_parquet_png_bytes(data, "snappy")
        after_compress = time.perf_counter()
        restored = decode_parquet_png_bytes(compressed)
        ok = restored == data
        scope = "byte_exact_table_chunks"
        input_object = "png_bytes_as_parquet_binary_chunks"
    else:
        raise ValueError(method)
    after_decompress = time.perf_counter()
    original_mb = len(data) / (1024 * 1024)
    compress_s = after_compress - start
    decompress_s = after_decompress - after_compress
    return {
        "compressed_size_bytes": len(compressed),
        "compression_time_ms": compress_s * 1000,
        "decompression_time_ms": decompress_s * 1000,
        "compression_ratio": len(compressed) / len(data) if data else 1.0,
        "space_saving_pct": (1.0 - len(compressed) / len(data)) * 100 if data else 0.0,
        "compression_throughput_MBps": original_mb / compress_s if compress_s else 0.0,
        "decompression_throughput_MBps": original_mb / decompress_s if decompress_s else 0.0,
        "integrity": "pass" if ok else "fail",
        "integrity_scope": scope,
        "compression_input_object": input_object,
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_end_to_end(measurements: list[dict], bandwidths: list[float]) -> list[dict]:
    rows = []
    for row in measurements:
        if row["integrity"] != "pass":
            continue
        original = int(row["original_size_bytes"])
        compressed = int(row["compressed_size_bytes"])
        for bandwidth in bandwidths:
            direct_ms = original * 8 / (bandwidth * 1_000_000) * 1000
            transfer_ms = compressed * 8 / (bandwidth * 1_000_000) * 1000
            total_ms = float(row["compression_time_ms"]) + transfer_ms + float(row["decompression_time_ms"])
            out = dict(row)
            out.update(
                {
                    "bandwidth_mbps": bandwidth,
                    "T_direct_ms": direct_ms,
                    "T_transfer_ms": transfer_ms,
                    "T_total_ms": total_ms,
                    "latency_reduction_pct": (1 - total_ms / direct_ms) * 100 if direct_ms else 0.0,
                }
            )
            rows.append(out)
    return rows


def plot_ratio(summary: pd.DataFrame, output: Path) -> None:
    data = summary.set_index("method").reindex(METHODS)
    x = range(len(METHODS))
    fig, axes = plt.subplots(2, 1, figsize=(15, 10))
    fig.suptitle("Seven Compression Methods on Video Frames: Compression Ratio", fontsize=16, fontweight="bold")
    axes[0].bar(x, data["compression_ratio"], color=[COLORS[m] for m in METHODS])
    axes[0].set_xticks(x, [DISPLAY[m] for m in METHODS], rotation=18, ha="right")
    axes[0].set_ylabel("wire/original PNG, lower is better")
    axes[0].set_title("Compression ratio by method")
    axes[0].grid(axis="y", alpha=0.25)
    for index, value in enumerate(data["compression_ratio"]):
        axes[0].text(index, value, f"{value:.2f}", ha="center", va="bottom", fontsize=8)
    axes[1].bar(x, data["space_saving_pct"], color=[COLORS[m] for m in METHODS])
    axes[1].set_xticks(x, [DISPLAY[m] for m in METHODS], rotation=18, ha="right")
    axes[1].set_ylabel("space saving (%)")
    axes[1].set_title("Transferred-byte reduction by method")
    axes[1].axhline(0, color="#334155", linewidth=1, linestyle="--")
    axes[1].grid(axis="y", alpha=0.25)
    for index, value in enumerate(data["space_saving_pct"]):
        axes[1].text(index, value, f"{value:.1f}%", ha="center", va="bottom" if value >= 0 else "top", fontsize=8)
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)


def plot_latency(end_to_end: pd.DataFrame, bandwidth: float, output: Path) -> None:
    part = end_to_end[end_to_end["bandwidth_mbps"] == bandwidth].copy()
    data = part.groupby("method", as_index=False).agg(
        end_to_end_ms=("T_total_ms", "mean"),
        latency_reduction_pct=("latency_reduction_pct", "mean"),
    )
    data = data.set_index("method").reindex(METHODS)
    direct = part.groupby("source_image")["T_direct_ms"].first().mean()
    methods = ["direct"] + METHODS
    labels = [DISPLAY[m] for m in methods]
    colors = [COLORS[m] for m in methods]
    x = range(len(methods))
    fig, axes = plt.subplots(2, 1, figsize=(15, 10))
    fig.suptitle(f"Seven Compression Methods on Video Frames: End-to-end Latency at {bandwidth:g} Mbps", fontsize=16, fontweight="bold")
    latency = [direct] + data["end_to_end_ms"].tolist()
    axes[0].bar(x, latency, color=colors)
    axes[0].set_xticks(x, labels, rotation=18, ha="right")
    axes[0].set_ylabel("milliseconds")
    axes[0].set_title("End-to-end latency: direct vs compressed")
    axes[0].grid(axis="y", alpha=0.25)
    for index, value in enumerate(latency):
        axes[0].text(index, value, f"{value:.1f}", ha="center", va="bottom", fontsize=8)
    reduction = [0.0] + data["latency_reduction_pct"].tolist()
    axes[1].bar(x, reduction, color=colors)
    axes[1].set_xticks(x, labels, rotation=18, ha="right")
    axes[1].set_ylabel("latency reduction (%)")
    axes[1].set_title("End-to-end latency reduction vs direct transmission")
    axes[1].axhline(0, color="#334155", linewidth=1, linestyle="--")
    axes[1].grid(axis="y", alpha=0.25)
    for index, value in enumerate(reduction):
        axes[1].text(index, value, f"{value:.1f}%", ha="center", va="bottom" if value >= 0 else "top", fontsize=8)
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)


def plot_throughput(summary: pd.DataFrame, output: Path) -> None:
    data = summary.set_index("method").reindex(METHODS)
    x = range(len(METHODS))
    width = 0.36
    fig, ax = plt.subplots(figsize=(12, 6))
    fig.suptitle("Seven Compression Methods on Video Frames: Codec Throughput", fontsize=16, fontweight="bold")
    ax.bar([i - width / 2 for i in x], data["compression_throughput_MBps"], width=width, color="#0070B8", label="compress")
    ax.bar([i + width / 2 for i in x], data["decompression_throughput_MBps"], width=width, color="#00B3B0", label="decompress")
    ax.set_yscale("log")
    ax.set_xticks(list(x), [DISPLAY[m] for m in METHODS], rotation=18, ha="right")
    ax.set_ylabel("MB/s, log scale")
    ax.set_title("Average compression and decompression throughput")
    ax.grid(axis="y", alpha=0.25, which="both")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run seven-codec compression comparison on extracted video-frame PNGs.")
    parser.add_argument("--input-dir", default=str(ROOT / "03_compression_evaluation" / "video-frame-compression" / "screenshots"))
    parser.add_argument("--output-dir", default=str(ROOT / "03_compression_evaluation" / "video-frame-compression"))
    parser.add_argument("--bandwidths-mbps", default="2,1000")
    args = parser.parse_args()

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)
    result_dir = output_dir / "results"
    figure_dir = output_dir / "figures"
    result_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)
    bandwidths = [float(item.strip()) for item in args.bandwidths_mbps.split(",") if item.strip()]

    measurement_rows = []
    for path in sorted(input_dir.glob("*.png")):
        data = path.read_bytes()
        print(f"Image {path.name}: {len(data)} bytes")
        for method in METHODS:
            print(f"  {method}")
            result = benchmark(data, method)
            row = {
                "source_image": path.name,
                "method": method,
                "method_label": DISPLAY[method],
                "original_size_bytes": len(data),
            }
            row.update(result)
            measurement_rows.append(row)

    end_to_end_rows = build_end_to_end(measurement_rows, bandwidths)
    write_csv(result_dir / "video-frame-seven-codec-measurements.csv", measurement_rows)
    write_csv(result_dir / "video-frame-seven-codec-end-to-end.csv", end_to_end_rows)

    measurements = pd.DataFrame(measurement_rows)
    summary = (
        measurements.groupby(["method", "method_label"], as_index=False)
        .agg(
            compression_ratio=("compression_ratio", "mean"),
            space_saving_pct=("space_saving_pct", "mean"),
            compression_time_ms=("compression_time_ms", "median"),
            decompression_time_ms=("decompression_time_ms", "median"),
            compression_throughput_MBps=("compression_throughput_MBps", "median"),
            decompression_throughput_MBps=("decompression_throughput_MBps", "median"),
        )
        .copy()
    )
    summary.to_csv(result_dir / "video-frame-seven-codec-summary.csv", index=False)
    end_to_end = pd.DataFrame(end_to_end_rows)
    plot_ratio(summary, figure_dir / "seven-codec-image-compression-ratio-and-saving.png")
    plot_latency(end_to_end, 2.0, figure_dir / "seven-codec-image-end-to-end-latency-2mbps.png")
    plot_latency(end_to_end, 1000.0, figure_dir / "seven-codec-image-high-bandwidth-latency-1000mbps.png")
    plot_throughput(summary, figure_dir / "seven-codec-image-throughput.png")
    print(f"Results written to {output_dir}")


if __name__ == "__main__":
    main()
