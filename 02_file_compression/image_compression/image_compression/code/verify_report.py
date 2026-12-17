"""Recompute Table 4-6 from archived frame measurements."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

IMAGES = Path(__file__).resolve().parents[1] / "results/validation-run"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check(name, actual, expected):
    if actual != expected:
        raise ValueError(f"{name}: got {actual!r}, expected {expected!r}")


def check_images():
    frames = json.loads((IMAGES / "run_metadata.json").read_text())["frames"]
    check("frame count", len(frames), 8)
    measurements = read(IMAGES / "measurements.csv")
    check("image and generic records", len(measurements), 120)
    grouped = defaultdict(list)
    for row in measurements:
        grouped[row["method_label"]].append(row)
    check("codec count", len(grouped), 15)
    for name, rows in grouped.items():
        check(name, sorted(r["source_image"] for r in rows), sorted(frames))
    table = read(IMAGES / "table-4-6.csv")
    check("image configurations", len(table), 8)
    for expected in table:
        name, *values = expected.values()
        rows = grouped[name]
        ratio = mean(int(r["output_bytes"]) / int(r["original_png_bytes"]) for r in rows)
        enc = mean(float(r["compression_time_ms"]) for r in rows)
        dec = mean(float(r["decompression_time_ms"]) for r in rows)
        ssim = mean(float(r["ssim"]) for r in rows)
        check(name, [f"{ratio:.4f}", f"{100*(1-ratio):.2f}%", f"{enc:.3f}", f"{dec:.3f}", f"{ssim:.4f}"], values)
    for bandwidth, expected in [(2, "59.86"), (1000, "1.94")]:
        total = mean(float(r["compression_time_ms"]) + int(r["output_bytes"]) * 8 / (bandwidth * 1000)
                     + float(r["decompression_time_ms"]) for r in grouped["JPEG q50"])
        check(f"JPEG q50 at {bandwidth} Mbps", f"{total:.2f}", expected)
    print("Table 4-6 OK: 8 configurations x 5 metrics, JPEG q50 at 2 and 1000 Mbps")


if __name__ == "__main__":
    check_images()
