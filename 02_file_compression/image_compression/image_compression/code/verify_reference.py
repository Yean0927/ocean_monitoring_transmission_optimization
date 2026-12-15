#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Audit saved encoded images, quality scores and transfer-time formulas."""

import csv
import gzip
import io
import math
from pathlib import Path

import numpy as np
from PIL import Image
from quality import ssim_rgb

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / "results/reference"


def close(actual, expected, tolerance=1e-6):
    if not math.isclose(float(actual), float(expected), abs_tol=tolerance, rel_tol=tolerance):
        raise ValueError(f"Mismatch: {actual} != {expected}")


def main():
    with (REF / "measurements.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 120 or len({(r['source_image'], r['suite'], r['method']) for r in rows}) != 120:
        raise ValueError("Expected 8 frames x (8 image methods + 7 generic methods)")
    quality_count, pixel_count = 0, 0
    for row in rows:
        raw = (ROOT / "screenshots" / row["source_image"]).read_bytes()
        close(len(raw), row["original_png_bytes"], 0)
        ratio = float(row["output_bytes"]) / len(raw)
        close(ratio, row["compression_ratio"])
        close((1-ratio)*100, row["space_saving_pct"])
        if row["suite"] == "generic":
            continue  # Legacy run saved byte-integrity outcomes, not encoded payloads.
        encoded = (ROOT / row["output_file"]).read_bytes()
        close(len(encoded), row["output_bytes"], 0)
        if row["method"] == "gzip_png":
            encoded = gzip.decompress(encoded)
            if encoded != raw:
                raise ValueError("Gzip byte restoration failed")
        with Image.open(io.BytesIO(raw)) as image:
            reference = np.asarray(image.convert("RGB"), dtype=np.float64)
        with Image.open(io.BytesIO(encoded)) as image:
            candidate = np.asarray(image.convert("RGB"), dtype=np.float64)
        if row["type"] == "lossless":
            if not np.array_equal(reference, candidate):
                raise ValueError(f"Pixel mismatch: {row['method']}")
            pixel_count += 1
        else:
            mse = np.mean((reference-candidate)**2)
            psnr = 10*np.log10(255**2/mse)
            ssim = ssim_rgb(reference, candidate)
            close(psnr, row["psnr_db"])
            close(ssim, row["ssim"])
            close((1-ssim)*100, row["structure_loss_pct"])
            quality_count += 1
    for name in ["video-frame-end-to-end-results.csv", "video-frame-seven-codec-end-to-end.csv"]:
        with (REF/name).open(newline="", encoding="utf-8-sig") as stream:
            for row in csv.DictReader(stream):
                original = float(row.get("original_png_bytes", row.get("original_size_bytes")))
                output = float(row.get("output_bytes", row.get("compressed_size_bytes")))
                bandwidth = float(row["bandwidth_mbps"])
                direct = original * 8 / (bandwidth*1e6)*1000
                compress = float(row.get("compression_time_ms", row.get("T_compress_ms")))
                decompress = float(row.get("decompression_time_ms", row.get("T_decompress_ms")))
                total = compress + output*8/(bandwidth*1e6)*1000 + decompress
                close(direct, row["T_direct_ms"])
                close(total, row["T_total_ms"])
    print(f"PASS: 120 byte-count/ratio records; {pixel_count} lossless pixel checks; "
          f"{quality_count} PSNR/SSIM comparisons; historical transfer-time formulas")


if __name__ == "__main__":
    main()
