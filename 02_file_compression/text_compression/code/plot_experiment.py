"""Export the 10 Mbps latency reduction and compression-ratio report figures."""

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.ticker import FormatStrFormatter

from hatch_patterns import VectorHatchHandler, hatch_artists


DATASETS = {
    "D1_big_buoy_weather": "D1\n大浮标气象表",
    "D2_weather_utf16": "D2 UTF-16\n气象表",
    "D3_wave_sensor": "D3\n波浪传感器表",
    "D4_ocean_current_log": "D4\n海流日志",
}
ALGORITHMS = {
    "lz4": ("LZ4", "#5086BC", "////"),
    "zstd_3": ("ZSTD-3", "#8EB9DF", "\\\\"),
    "gzip": ("Gzip", "#AFCEE6", ".."),
    "gorilla": ("Gorilla", "#FFD27A", "xx"),
    "chimp": ("Chimp", "#B6B6B6", ""),
    "parquet_zstd": ("Parquet+ZSTD", "#E77A6A", "++"),
    "parquet_snappy": ("Parquet+Snappy", "#729FC7", "//"),
}


def configure_fonts():
    mac_font = Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf")
    if mac_font.is_file():
        font_manager.fontManager.addfont(mac_font)
    available = set(font_manager.get_font_names())
    for family in ("Arial Unicode MS", "Noto Sans CJK SC", "Microsoft YaHei", "SimHei", "PingFang SC"):
        if family in available:
            return family
    raise ValueError("Figure export requires a Chinese font such as Noto Sans CJK SC")


def draw_figure(values, path, ylabel, limits, ticks, *, latency, font):
    figure, ax = plt.subplots(figsize=(8, 6))
    figure.subplots_adjust(left=0.165, right=0.985, bottom=0.19, top=0.97)
    centers = np.arange(len(DATASETS))
    width = 0.12
    handles = []
    patterned = []
    for index, (name, color, pattern) in enumerate(ALGORITHMS.values()):
        bars = ax.bar(centers + (index - 3) * width, values[index], width=width,
                      color=color, edgecolor="none", zorder=3)
        patterned.extend((bar, pattern) for bar in bars)
        handles.append(Patch(facecolor=color, hatch=pattern, label=name))
    ax.set(xlim=(-0.57, 3.57), ylim=limits, yticks=ticks)
    ax.yaxis.set_major_formatter(FormatStrFormatter("%.0f" if latency else "%.1f"))
    ax.set_xticks(centers, list(DATASETS.values()), fontsize=14, fontfamily=font)
    ax.set_xlabel("数据集", labelpad=10, fontfamily=font)
    ax.set_ylabel(ylabel, labelpad=10, fontfamily=font)
    ax.tick_params(axis="y", labelsize=16, width=1.2, length=4, pad=5)
    ax.tick_params(axis="x", width=1.2, length=4, pad=6)
    for spine in ax.spines.values():
        spine.set_color("#2C2C2C")
    legend = ax.legend(handles=handles, handler_map={Patch: VectorHatchHandler()},
                       loc="lower right" if latency else "upper right", fontsize=12,
                       handlelength=1.1, handleheight=1.1, handletextpad=0.35,
                       labelspacing=0.36, borderaxespad=0.55, borderpad=0,
                       title="10 Mbps" if latency else "压缩算法", title_fontsize=12)
    if not latency:
        legend.get_title().set_fontfamily(font)
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    box = legend.get_window_extent(renderer)
    legend_left = ax.transData.inverted().transform((box.x0, box.y0))[0]
    for level in ticks:
        if latency and level == 0:
            continue
        y = ax.transData.transform((0, level))[1]
        right = legend_left - 0.025 if box.y0 <= y <= box.y1 else 3.57
        ax.hlines(level, -0.57, right, color="#E8E8E8", linewidth=0.8, zorder=0.5)
    if latency:
        ax.axhline(0, color="#6B7280", linewidth=0.9, linestyle="--", zorder=2)
    for bar, pattern in patterned:
        bounds = bar.get_window_extent(renderer).transformed(figure.dpi_scale_trans.inverted()).bounds
        for artist in hatch_artists(bounds, pattern, figure.dpi_scale_trans):
            ax.add_artist(artist)
    figure.savefig(path.with_suffix(".png"), dpi=300)
    figure.savefig(path.with_suffix(".pdf"))
    plt.close(figure)


def plot_report_figures(rows, output_dir):
    at_10 = [row for row in rows if row["status"] == "complete" and row["bandwidth_mbps"] == 10]
    expected = {(dataset, algorithm) for dataset in DATASETS for algorithm in ALGORITHMS}
    index = {(row["dataset"], row["algorithm"]): row for row in at_10}
    if len(at_10) != len(expected) or index.keys() != expected:
        raise ValueError("Report figures need one complete 10 Mbps result for every D1–D4 dataset and codec")
    if any(row["file_count"] != 3 or row["file_aggregation"] != "equal_files"
           for row in at_10 if row["dataset"] == "D4_ocean_current_log"):
        raise ValueError("Report figures need three independently measured D4 files")

    font = configure_fonts()
    plt.rcParams.update({
        "font.family": ["Arial", "DejaVu Sans"], "font.size": 10, "axes.labelsize": 20,
        "axes.linewidth": 1.2, "pdf.fonttype": 42, "legend.frameon": False, "savefig.facecolor": "white",
    })
    latency = np.array([[index[dataset, algorithm]["mean_latency_reduction_pct"] for dataset in DATASETS]
                        for algorithm in ALGORITHMS])
    ratio = np.array([[index[dataset, algorithm]["mean_compression_ratio"] for dataset in DATASETS]
                      for algorithm in ALGORITHMS])
    if not np.all(np.isfinite(latency)) or not np.all(np.isfinite(ratio)):
        raise ValueError("Report figures need finite latency reductions and compression ratios")
    lower = min(-100, 25 * math.floor(latency.min() / 25))
    upper = max(0.86, math.ceil(ratio.max() / 0.2) * 0.2)
    output_dir.mkdir(parents=True, exist_ok=True)
    draw_figure(latency, output_dir / "fig3-latency-reduction-10mbps", "时延缩短率 (%)",
                (lower, 100), np.arange(lower, 101, 25), latency=True, font=font)
    draw_figure(ratio, output_dir / "fig4-compression-ratio", "压缩比",
                (0, upper), np.arange(0, upper + 0.001, 0.2), latency=False, font=font)
