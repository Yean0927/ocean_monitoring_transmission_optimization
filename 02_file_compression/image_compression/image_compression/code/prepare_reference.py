#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Normalize archived CSVs without changing their measured values."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/reference"


def read(name):
    with (RESULTS / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    qualities = {(r["source_image"], r["method"]): r for r in read("video-frame-lossy-quality-metrics.csv")}
    normalized = []
    for row in read("video-frame-compression-measurements.csv"):
        q = qualities.get((row["source_image"], row["method"]))
        normalized.append(dict(
            source_image=row["source_image"], suite="image", method=row["method"],
            method_label=row["method_label"], type=row["type"], original_png_bytes=row["original_png_bytes"],
            output_bytes=row["output_bytes"], compression_ratio=row["compression_ratio"],
            space_saving_pct=row["space_saving_pct"], compression_time_ms=row["compression_time_ms"],
            decompression_time_ms=row["decompression_time_ms"], psnr_db=row["psnr_db"],
            ssim=q["ssim"] if q else "1", structure_loss_pct=q["structure_loss_pct"] if q else "0",
            integrity_scope="rgb_pixels" if row["type"] == "lossless" else "lossy_quality_evaluated",
            output_file=row["output_file"],
        ))
    for row in read("video-frame-seven-codec-measurements.csv"):
        if row["integrity"] != "pass":
            raise ValueError("Historical byte-integrity failure")
        normalized.append(dict(
            source_image=row["source_image"], suite="generic", method=row["method"],
            method_label=row["method_label"], type="lossless", original_png_bytes=row["original_size_bytes"],
            output_bytes=row["compressed_size_bytes"], compression_ratio=row["compression_ratio"],
            space_saving_pct=row["space_saving_pct"], compression_time_ms=row["compression_time_ms"],
            decompression_time_ms=row["decompression_time_ms"], psnr_db="inf", ssim="1", structure_loss_pct="0",
            integrity_scope="png_bytes", output_file="",
        ))
    with (RESULTS / "measurements.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(normalized[0]))
        writer.writeheader()
        writer.writerows(normalized)
    print(f"Normalized {len(normalized)} historical measurements")


if __name__ == "__main__":
    main()
