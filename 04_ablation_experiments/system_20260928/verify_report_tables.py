#!/usr/bin/env python3
"""从 40 个逐文件 CSV 只读复算第 6 章，不读取汇总表，也不调用仿真。"""
import argparse
import csv
from math import fsum
from pathlib import Path
from statistics import mean, stdev

H = 3600.0
SEEDS = range(31, 36)
MODULE = Path(__file__).resolve().parents[1]
ARCHIVE = MODULE / "results/final_five_seeds"
LOST = {"source_dropped", "cache_evicted"}
PENDING = {"assembling", "encoding", "queued", "in_service", "in_transport", "decoding"}

# 按 PDF 显示精度列出各指标的均值、样本标准差，仅用于比较。
TABLE_61 = {
    "FULL":           "98.339 0.000 0.000 0.000 1.661 0.000 387.779 0.596",
    "WO_PROTOCOL":    "62.471 25.160 27.335 14.506 10.195 10.697 1291.310 86.687",
    "WO_COMPRESSION": "36.638 1.720 48.920 4.630 14.442 6.331 1382.163 12.870",
    "WO_CACHE":       "81.243 0.180 17.097 0.180 1.661 3.016e-04 654.363 4.112",
    "BASELINE":       "15.207 0.125 83.133 0.125 1.661 0.000 1830.135 1.952",
    "ADD_PROTOCOL":   "29.688 0.409 57.706 0.409 12.607 0.000 1489.347 16.144",
    "ADD_COMPRESSION": "41.466 14.011 54.684 9.119 3.850 4.895 1326.587 84.260",
    "ADD_CACHE":      "16.571 0.298 78.038 0.375 5.391 0.119 1806.826 47.008",
}
TABLE_62 = {"PROTOCOL": "35.869 14.481", "COMPRESSION": "61.701 26.259", "CACHE": "17.097 1.364"}


def read_run(path, source):
    generated, delivered = [0] * 3, [0] * 3
    lost, weighted = 0, []
    inputs = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            stream, status = int(row["stream"]), row["status"]
            size, raw = int(row["generated_raw_bytes"]), int(row["raw_file_bytes"])
            start, done = float(row["first_s"]), float(row["decoded_s"])
            if not (0 <= stream < 6 and 0 < size <= raw and 0 <= start < H):
                raise ValueError(f"{path} id={row['id']}: 非法源记录")
            inputs.append((int(row["id"]), stream, size, raw, start))
            kind = 0 if stream < 4 else stream - 3  # D1–D4 合并、V1、I1
            generated[kind] += size
            end = H
            if status == "delivered":
                if size != raw or not start <= float(row["received_s"]) <= done <= H:
                    raise ValueError(f"{path} id={row['id']}: 送达记录不完整或超出窗口")
                delivered[kind] += size
                end = done
            elif status in LOST:
                lost += size
            elif status not in PENDING:
                raise ValueError(f"{path} id={row['id']}: 未知状态 {status}")
            weighted.append(size * (end - start))
    if not inputs or len({r[0] for r in inputs}) != len(inputs):
        raise ValueError(f"{path}: 没有记录或文件编号重复")
    if not all(generated):
        raise ValueError(f"{path}: 缺少文本、视频或图片数据")
    if source is not None and inputs != source:
        raise ValueError(f"{path}: 各组或各种子的源记录不一致")
    g, d = sum(generated), sum(delivered)
    rates = tuple(100 * x / g for x in (d, lost, g - d - lost))
    types = tuple(100 * x / y for x, y in zip(delivered, generated))
    return inputs, rates + (fsum(weighted) / g,) + types


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ARCHIVE, help="含 seed-31 至 seed-35 的目录")
    args = parser.parse_args()
    means, mismatches = {}, []

    def compare(label, values, expected):
        refs = expected.split()
        if len(values) != len(refs):
            raise ValueError(f"{label}: 指标数量与 PDF 不一致")
        cells = [format(x, ".3e" if "e" in ref else ".3f") for x, ref in zip(values, refs)]
        display = [" ± ".join(cells[i:i+2]) for i in range(0, 8, 2)] if len(cells) == 8 else cells
        print(label, " | ".join(display))
        if cells != refs:
            mismatches.append(f"{label} PDF 原值为 {expected}")

    source = None
    print("表 6-1  送达率 (%) | 已确认丢失率 (%) | 待完成率 (%) | 受限平均送达时间 (s)")
    for group, expected in TABLE_61.items():
        runs = []
        for seed in SEEDS:
            inputs, metrics = read_run(args.results / f"seed-{seed}/{group}.csv", source)
            if source is None:
                source = inputs
            runs.append(metrics)
        columns = list(zip(*runs))
        means[group] = tuple(map(mean, columns))
        compare(group, [x for c in columns[:4] for x in (mean(c), stdev(c))], expected)

    print("表 6-2  移除后的下降 | 加入后的提升（百分点，使用未舍入均值）")
    full, base = means["FULL"], means["BASELINE"]
    for module, expected in TABLE_62.items():
        compare(module, (full[0] - means["WO_" + module][0], means["ADD_" + module][0] - base[0]), expected)
    compare("完整系统相对基础组的送达率提升（百分点）、时间缩短率 (%)", (full[0] - base[0], 100 * (1 - full[3] / base[3])), "83.133 78.811")
    compare("完整系统文本、视频、图片送达率 (%)", full[4:], "99.927 97.913 99.862")
    if mismatches:
        raise SystemExit("与 PDF 有差异\n" + "\n".join(mismatches))
    print(f"PASS  40 次运行，每次 {len(source)} 条逐文件记录（含未完整生成的对象）。表 6-1、表 6-2 及以上正文数值均与 PDF 显示精度一致。")


if __name__ == "__main__":
    main()
