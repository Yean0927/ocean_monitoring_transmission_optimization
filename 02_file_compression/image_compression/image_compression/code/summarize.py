#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Recompute tables and publication-size figures from saved measurements."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ORDER = ["png_opt", "gzip_png", "webp_lossless", "jpeg_q90", "jpeg_q75", "jpeg_q50", "webp_q80", "webp_q60",
         "lz4", "zstd_3", "gzip", "gorilla", "chimp", "parquet_zstd", "parquet_snappy"]
COLORS = ["#0070B8", "#C2D0EA", "#00B3B0", "#245F83", "#4EA660", "#82BDB7", "#147D82", "#79CAFB"]


def save_bar(labels, series, ylabel, path, colors=None):
    fig, ax = plt.subplots(figsize=(8, 6))
    x = np.arange(len(labels))
    width = 0.8 / len(series)
    for i, (name, values) in enumerate(series.items()):
        bars = ax.bar(x + (i - (len(series)-1)/2)*width, values, width=width,
                      label=name, color=(colors if colors and len(series) == 1 else COLORS[i]))
        if len(series) == 1:
            ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=10)
    ax.set_xticks(x, labels, rotation=32, ha="right", fontweight="bold")
    ax.set_ylabel(ylabel, fontsize=16, fontweight="bold")
    ax.tick_params(axis="both", labelsize=11)
    ax.grid(axis="y", alpha=0.18)
    ax.set_axisbelow(True)
    ax.axhline(0, color="#334155", linewidth=0.7)
    if len(series) > 1:
        ax.legend(frameon=False)
    ax.margins(y=0.18)
    fig.subplots_adjust(left=0.15, right=0.98, bottom=0.28, top=0.97)
    for extension in ["png", "pdf"]:
        fig.savefig(path.with_suffix("." + extension), dpi=180)
    plt.close(fig)


def summarize(input_path, output, bandwidths=(2, 1000)):
    df = pd.read_csv(input_path)
    if df.empty or df.duplicated(["source_image", "suite", "method"]).any():
        raise ValueError("Expected one measurement per frame, suite and method")
    if (df.original_png_bytes <= 0).any() or (df.output_bytes <= 0).any():
        raise ValueError("Invalid byte counts")
    if any(b <= 0 for b in bandwidths):
        raise ValueError("Bandwidth must be positive")
    output = Path(output)
    figures = output / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    df["compression_ratio"] = df.output_bytes / df.original_png_bytes
    df["space_saving_pct"] = (1 - df.compression_ratio) * 100
    df["encode_MiB_s"] = df.original_png_bytes / 2**20 / (df.compression_time_ms / 1000)
    df["decode_MiB_s"] = df.original_png_bytes / 2**20 / (df.decompression_time_ms / 1000)
    keys = ["suite", "method", "method_label", "type"]
    summary = df.groupby(keys, as_index=False).agg(
        frame_count=("source_image", "count"), compression_ratio=("compression_ratio", "mean"),
        space_saving_pct=("space_saving_pct", "mean"), encode_ms=("compression_time_ms", "mean"),
        decode_ms=("decompression_time_ms", "mean"), encode_MiB_s=("encode_MiB_s", "mean"),
        decode_MiB_s=("decode_MiB_s", "mean"), psnr_db=("psnr_db", "mean"),
        ssim=("ssim", "mean"), structure_loss_pct=("structure_loss_pct", "mean"),
        original_bytes_sum=("original_png_bytes", "sum"), output_bytes_sum=("output_bytes", "sum"),
    )
    summary["weighted_space_saving_pct"] = (1-summary.output_bytes_sum/summary.original_bytes_sum)*100
    summary["sort"] = summary.method.map({name: i for i, name in enumerate(ORDER)})
    summary = summary.sort_values("sort").drop(columns="sort")
    summary.to_csv(output / "summary.csv", index=False, encoding="utf-8-sig")
    end = []
    for bandwidth in bandwidths:
        part = df.copy()
        part["bandwidth_mbps"] = bandwidth
        part["T_direct_ms"] = part.original_png_bytes * 8 / (bandwidth * 1e6) * 1000
        part["T_transfer_ms"] = part.output_bytes * 8 / (bandwidth * 1e6) * 1000
        part["T_total_ms"] = part.compression_time_ms + part.T_transfer_ms + part.decompression_time_ms
        part["latency_reduction_pct"] = (1-part.T_total_ms/part.T_direct_ms)*100
        end.append(part)
    end = pd.concat(end, ignore_index=True)
    end.to_csv(output / "end_to_end.csv", index=False, encoding="utf-8-sig")
    latency = end.groupby(keys + ["bandwidth_mbps"], as_index=False)[
        ["T_direct_ms", "T_transfer_ms", "T_total_ms", "latency_reduction_pct"]].mean()
    latency.to_csv(output / "latency_summary.csv", index=False, encoding="utf-8-sig")
    for suite in summary.suite.unique():
        part = summary[summary.suite == suite]
        save_bar(part.method_label, {"saving": part.space_saving_pct}, "Space saving (%)",
                 figures / f"{suite}-space-saving", [COLORS[i % len(COLORS)] for i in range(len(part))])
        for bandwidth in bandwidths:
            subset = latency[(latency.suite == suite) & (latency.bandwidth_mbps == bandwidth)].set_index("method").loc[part.method]
            save_bar(subset.method_label, {"Direct": subset.T_direct_ms, "Compressed": subset.T_total_ms},
                     "Latency (ms)", figures / f"{suite}-latency-{bandwidth:g}mbps")
    lossy = summary[(summary.suite == "image") & (summary.type == "lossy")]
    if not lossy.empty:
        save_bar(lossy.method_label, {"structure loss": lossy.structure_loss_pct}, "(1 - SSIM) (%)",
                 figures / "image-ssim-loss", COLORS[:len(lossy)])
        save_bar(lossy.method_label, {"PSNR": lossy.psnr_db}, "PSNR (dB)",
                 figures / "image-psnr", COLORS[:len(lossy)])
    lines = ["# Result tables", "", "Per-frame arithmetic means. Timing scope differs between suites; see README.", "",
             "| Method | Suite | Saving (%) | Encode (ms) | Decode (ms) | PSNR (dB) | SSIM |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for row in summary.itertuples():
        lines.append(f"| {row.method_label} | {row.suite} | {row.space_saving_pct:.3f} | {row.encode_ms:.3f} | {row.decode_ms:.3f} | {row.psnr_db:.3f} | {row.ssim:.5f} |")
    (output / "tables.md").write_text("\n".join(lines) + "\n")
    print(f"Wrote tables and figures to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "results/reference/measurements.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/reference-replot")
    parser.add_argument("--bandwidths", type=float, nargs="+", default=[2, 1000])
    args = parser.parse_args()
    summarize(args.input, args.output, args.bandwidths)
