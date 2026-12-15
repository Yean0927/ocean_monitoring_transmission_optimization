#!/usr/bin/env python3
"""Compute SSIM-based lossy quality metrics for video-frame image codecs."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parents[2] / "08_algorithm_docs" / "python-packages"
if PACKAGE_DIR.exists():
    sys.path.insert(0, str(PACKAGE_DIR))

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WORKDIR = ROOT / "03_compression_evaluation" / "video-frame-compression"

COLORS = {
    "JPEG q90": "#0070b8",
    "JPEG q75": "#00b3b0",
    "JPEG q50": "#7cc7c3",
    "WebP q80": "#244a7f",
    "WebP q60": "#6aa6d8",
}


def load_rgb(path: Path) -> np.ndarray:
    with Image.open(path) as img:
        return np.asarray(img.convert("RGB"), dtype=np.float64)


def ssim_rgb(reference: np.ndarray, candidate: np.ndarray) -> float:
    """Compute local-window SSIM averaged over RGB channels.

    This follows the common SSIM formulation with an 11x11-like Gaussian
    window (sigma=1.5). The result is more meaningful than global SSIM for
    image-codec artifacts because it evaluates local contrast and structure.
    """
    if reference.shape != candidate.shape:
        raise ValueError(f"shape mismatch: {reference.shape} vs {candidate.shape}")

    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    values = []
    for channel in range(3):
        x = reference[:, :, channel]
        y = candidate[:, :, channel]
        mux = gaussian_filter(x, sigma=1.5, mode="reflect")
        muy = gaussian_filter(y, sigma=1.5, mode="reflect")
        mux2 = mux * mux
        muy2 = muy * muy
        muxy = mux * muy
        sigx2 = gaussian_filter(x * x, sigma=1.5, mode="reflect") - mux2
        sigy2 = gaussian_filter(y * y, sigma=1.5, mode="reflect") - muy2
        sigxy = gaussian_filter(x * y, sigma=1.5, mode="reflect") - muxy
        numerator = (2.0 * muxy + c1) * (2.0 * sigxy + c2)
        denominator = (mux2 + muy2 + c1) * (sigx2 + sigy2 + c2)
        values.append(float(np.mean(numerator / denominator)))
    return float(np.mean(values))


def plot_quality(summary: pd.DataFrame, out: Path) -> None:
    lossy = summary.sort_values("mean_space_saving_pct")
    labels = lossy["method_label"].tolist()
    colors = [COLORS.get(label, "#64748b") for label in labels]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8), dpi=180)
    fig.patch.set_facecolor("#ffffff")

    ax = axes[0]
    ax.scatter(lossy["mean_space_saving_pct"], lossy["mean_ssim"], s=190, c=colors, edgecolors="#152033", linewidths=0.8)
    for _, row in lossy.iterrows():
        ax.annotate(row["method_label"], (row["mean_space_saving_pct"], row["mean_ssim"]), xytext=(7, 5), textcoords="offset points", fontsize=10, color="#152033")
    ax.set_title("Transmission saving vs SSIM", fontsize=15, fontweight="bold", color="#152033")
    ax.set_xlabel("Space saving (%)", fontsize=12)
    ax.set_ylabel("Mean SSIM (higher is better)", fontsize=12)
    ax.grid(True, axis="both", alpha=0.22)
    ax.set_ylim(max(0.82, lossy["mean_ssim"].min() - 0.02), 1.005)

    ax = axes[1]
    bars = ax.bar(labels, lossy["mean_structure_loss_pct"], color=colors, edgecolor="#152033", linewidth=0.7)
    ax.set_title("Estimated structure/detail loss", fontsize=15, fontweight="bold", color="#152033")
    ax.set_ylabel("(1 - SSIM) * 100%", fontsize=12)
    ax.tick_params(axis="x", rotation=18, labelsize=10)
    ax.grid(True, axis="y", alpha=0.22)
    for bar, value in zip(bars, lossy["mean_structure_loss_pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05, f"{value:.2f}%", ha="center", va="bottom", fontsize=10, color="#152033")

    fig.suptitle("Lossy Image Codec Quality Evaluation", fontsize=19, fontweight="bold", color="#111827")
    fig.text(0.5, 0.03, "SSIM is computed from decoded images against the original PNG frame; structure loss is an intuitive report metric, not literal lost pixels.", ha="center", fontsize=10, color="#475569")
    plt.tight_layout(rect=[0, 0.06, 1, 0.92])
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute SSIM and structure-loss metrics for lossy video-frame codecs.")
    parser.add_argument("--workdir", default=str(DEFAULT_WORKDIR))
    args = parser.parse_args()

    workdir = Path(args.workdir)
    measurements_path = workdir / "results" / "video-frame-compression-measurements.csv"
    screenshots_dir = workdir / "screenshots"
    results_dir = workdir / "results"
    figures_dir = workdir / "figures"
    results_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(measurements_path)
    lossy = df[df["type"] == "lossy"].copy()
    rows = []
    for _, row in lossy.iterrows():
        ref_path = screenshots_dir / row["source_image"]
        out_path = workdir / row["output_file"]
        reference = load_rgb(ref_path)
        candidate = load_rgb(out_path)
        ssim = ssim_rgb(reference, candidate)
        rows.append({
            "source_image": row["source_image"],
            "method": row["method"],
            "method_label": row["method_label"],
            "space_saving_pct": row["space_saving_pct"],
            "psnr_db": row["psnr_db"],
            "ssim": ssim,
            "structure_loss_pct": (1.0 - ssim) * 100.0,
            "output_file": row["output_file"],
        })

    quality = pd.DataFrame(rows)
    quality.to_csv(results_dir / "video-frame-lossy-quality-metrics.csv", index=False)

    summary = quality.groupby(["method", "method_label"], as_index=False).agg(
        mean_space_saving_pct=("space_saving_pct", "mean"),
        mean_psnr_db=("psnr_db", "mean"),
        mean_ssim=("ssim", "mean"),
        mean_structure_loss_pct=("structure_loss_pct", "mean"),
        max_structure_loss_pct=("structure_loss_pct", "max"),
    )
    order = ["jpeg_q90", "jpeg_q75", "jpeg_q50", "webp_q80", "webp_q60"]
    summary["sort_order"] = summary["method"].map({m: i for i, m in enumerate(order)})
    summary = summary.sort_values("sort_order").drop(columns=["sort_order"])
    summary.to_csv(results_dir / "video-frame-lossy-quality-summary.csv", index=False)

    plot_quality(summary, figures_dir / "lossy-ssim-structure-loss.png")

    print(summary.to_string(index=False, formatters={
        "mean_space_saving_pct": "{:.2f}".format,
        "mean_psnr_db": "{:.2f}".format,
        "mean_ssim": "{:.4f}".format,
        "mean_structure_loss_pct": "{:.2f}".format,
        "max_structure_loss_pct": "{:.2f}".format,
    }))


if __name__ == "__main__":
    main()
