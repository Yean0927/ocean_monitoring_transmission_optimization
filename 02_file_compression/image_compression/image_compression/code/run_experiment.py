#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Benchmark image encoders and byte-stream adapters on PNG frames."""

import argparse
import csv
import gzip
import hashlib
import importlib.metadata
import io
import json
import platform
import statistics
import time
from pathlib import Path

import lz4.frame
import numpy as np
import zstandard
from PIL import Image, features

from generic_codecs import (
    encode_numeric_png_bytes, decode_numeric_png_bytes,
    encode_parquet_png_bytes, decode_parquet_png_bytes,
)
from quality import ssim_rgb
from summarize import summarize

ROOT = Path(__file__).resolve().parents[1]
IMAGE_METHODS = {
    "png_opt": "PNG optimized", "gzip_png": "Gzip on PNG",
    "webp_lossless": "WebP lossless", "jpeg_q90": "JPEG q90",
    "jpeg_q75": "JPEG q75", "jpeg_q50": "JPEG q50",
    "webp_q80": "WebP q80", "webp_q60": "WebP q60",
}
GENERIC_METHODS = {
    "lz4": "LZ4", "zstd_3": "ZSTD-3", "gzip": "Gzip",
    "gorilla": "Gorilla", "chimp": "Chimp",
    "parquet_zstd": "Parquet+ZSTD", "parquet_snappy": "Parquet+Snappy",
}


def encode_image(method, raw, rgb):
    if method == "gzip_png":
        return gzip.compress(raw, compresslevel=6, mtime=0)
    buffer = io.BytesIO()
    if method == "png_opt":
        rgb.save(buffer, format="PNG", optimize=True)
    elif method == "webp_lossless":
        rgb.save(buffer, format="WEBP", lossless=True, method=6)
    elif method.startswith("jpeg_"):
        rgb.save(buffer, format="JPEG", quality=int(method.split("q")[1]),
                 optimize=True, subsampling=2)
    else:
        rgb.save(buffer, format="WEBP", quality=int(method.split("q")[1]), method=6)
    return buffer.getvalue()


def decode_image(method, encoded):
    data = gzip.decompress(encoded) if method == "gzip_png" else encoded
    with Image.open(io.BytesIO(data)) as decoded:
        return decoded.convert("RGB").copy()


def encode_generic(method, raw):
    if method == "lz4":
        return lz4.frame.compress(raw, compression_level=0)
    if method == "zstd_3":
        return zstandard.ZstdCompressor(level=3).compress(raw)
    if method == "gzip":
        return gzip.compress(raw, compresslevel=6, mtime=0)
    if method in {"gorilla", "chimp"}:
        return encode_numeric_png_bytes(raw, method)
    return encode_parquet_png_bytes(raw, "zstd" if method == "parquet_zstd" else "snappy")


def decode_generic(method, encoded):
    if method == "lz4":
        return lz4.frame.decompress(encoded)
    if method == "zstd_3":
        return zstandard.ZstdDecompressor().decompress(encoded)
    if method == "gzip":
        return gzip.decompress(encoded)
    if method in {"gorilla", "chimp"}:
        return decode_numeric_png_bytes(encoded)
    return decode_parquet_png_bytes(encoded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "screenshots")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/current")
    parser.add_argument("--suite", choices=["image", "generic", "all"], default="all")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--limit", type=int, default=0, help="0 means all frames")
    parser.add_argument("--bandwidths", type=float, nargs="+", default=[2, 1000])
    args = parser.parse_args()
    if args.repeat < 1 or args.limit < 0 or any(b <= 0 for b in args.bandwidths):
        parser.error("repeat and bandwidths must be positive; limit must be nonnegative")
    args.output = args.output.resolve()
    if args.output == ROOT / "results/validation-run" or (ROOT / "results/validation-run") in args.output.parents:
        parser.error("Choose outputs/<run-name> to protect the archived measurements for Table 4-6")
    if (args.output / "measurements.csv").exists():
        parser.error("Output already has measurements; select a new --output directory")
    frames = sorted(args.input.glob("*.png"))
    if args.limit:
        frames = frames[:args.limit]
    if not frames:
        parser.error("No PNG inputs found")
    if args.suite != "generic" and not features.check("webp"):
        parser.error("Pillow must be built with WebP support")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "encoded").mkdir(exist_ok=True)
    rows = []
    suites = ["image", "generic"] if args.suite == "all" else [args.suite]
    for path in frames:
        raw = path.read_bytes()
        with Image.open(path) as source:
            rgb = source.convert("RGB").copy()
        reference = np.asarray(rgb, dtype=np.float64)
        for suite in suites:
            methods = IMAGE_METHODS if suite == "image" else GENERIC_METHODS
            for method, label in methods.items():
                encode = (lambda: encode_image(method, raw, rgb)) if suite == "image" else (lambda: encode_generic(method, raw))
                decode = (lambda data: decode_image(method, data)) if suite == "image" else (lambda data: decode_generic(method, data))
                decode(encode())  # Warm up codec imports and allocations before timing.
                compress_ms, decompress_ms = [], []
                for _ in range(args.repeat):
                    start = time.perf_counter()
                    encoded = encode()
                    middle = time.perf_counter()
                    restored = decode(encoded)
                    finish = time.perf_counter()
                    compress_ms.append((middle - start) * 1000)
                    decompress_ms.append((finish - middle) * 1000)
                lossless = suite == "generic" or method in {"png_opt", "gzip_png", "webp_lossless"}
                if suite == "image":
                    candidate = np.asarray(restored, dtype=np.float64)
                    mse = float(np.mean((reference - candidate) ** 2))
                    psnr = float("inf") if mse == 0 else 10 * np.log10(255 ** 2 / mse)
                    ssim = ssim_rgb(reference, candidate)
                    if lossless and not np.array_equal(reference, candidate):
                        raise ValueError(f"Pixel integrity failed: {path.name} {method}")
                else:
                    if restored != raw:
                        raise ValueError(f"Byte integrity failed: {path.name} {method}")
                    psnr, ssim = float("inf"), 1.0
                ext = ("gz" if method == "gzip_png" else "png" if method == "png_opt" else
                       "jpg" if method.startswith("jpeg") else "webp") if suite == "image" else "bin"
                output_file = f"encoded/{path.stem}.{method}.{ext}"
                (args.output / output_file).write_bytes(encoded)
                rows.append(dict(
                    source_image=path.name, suite=suite, method=method, method_label=label,
                    type="lossless" if lossless else "lossy", original_png_bytes=len(raw),
                    output_bytes=len(encoded), compression_ratio=len(encoded) / len(raw),
                    space_saving_pct=(1 - len(encoded) / len(raw)) * 100,
                    compression_time_ms=statistics.median(compress_ms),
                    decompression_time_ms=statistics.median(decompress_ms),
                    psnr_db=psnr, ssim=ssim, structure_loss_pct=(1 - ssim) * 100,
                    integrity_scope="png_bytes" if suite == "generic" else "rgb_pixels" if lossless else "lossy_quality_evaluated",
                    output_file=output_file,
                ))
                print(f"{path.name} {method}: ratio={len(encoded)/len(raw):.4f}", flush=True)
    with (args.output / "measurements.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    metadata = dict(
        python=platform.python_version(), system=platform.platform(), machine=platform.machine(),
        repeat=args.repeat, aggregation="median per frame; arithmetic mean across frames",
        frames={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in frames},
        packages={p: importlib.metadata.version(p) for p in
                  ["Pillow", "numpy", "scipy", "pandas", "matplotlib", "lz4", "zstandard", "pyarrow"]},
        encoding={"JPEG": "quality=90/75/50, optimize=True, subsampling=2",
                  "WebP": "method=6; lossless=True or quality=80/60", "PNG": "optimize=True"},
        timing="Preloaded RGB image or PNG bytes; excludes I/O, quality metrics and equality checks",
        transfer_model="PNG/output bytes * 8 / bandwidth; no ns-3 invocation, RTT or loss",
    )
    (args.output / "run_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    summarize(args.output / "measurements.csv", args.output, args.bandwidths)


if __name__ == "__main__":
    main()
