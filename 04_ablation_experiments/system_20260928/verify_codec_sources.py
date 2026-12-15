#!/usr/bin/env python3
"""复算第六章采用的历史文本选型，并按视频文件名核对 2 Mbps 方案。"""
import argparse
import csv
import json
from collections import defaultdict
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_NOTE = (
    "第六章归档选型依据见 04_ablation_experiments/system_20260928/README.md 的“压缩算法来源”。"
    "文本沿用历史 CD 五算法（2 Mbps、CPU=100、压缩后分片 1448 B），"
    "D1、D3 用 Parquet+ZSTD，D2 用 Gzip，D4 用 Chimp。视频对应附表 3 的 2 Mbps 列，"
    "文件 1、7 用 H.264，其余用 H.265。图片预设 JPEG Q75。实际载荷和处理时间以本次输入清单为准。"
)
ROOT = HERE.parents[1]
TEXT = ROOT / "data/compression_reference_results/compression_experiment_CD_optimized_cpu100"
VIDEO = ROOT / "02_file_compression/weak_cpu_docker/experiment_report_without_decode.md"
CANDIDATES = {"gzip", "parquet_zstd", "parquet_snappy", "chimp", "gorilla"}
CODECS = {"gzip": "gzip6", "parquet_zstd": "parquet_zstd6", "chimp": "chimp_python_d4_semantic_1024"}


def scenario(filename):
    with (TEXT / filename).open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if (float(row["bandwidth_mbps"]), int(row["cpu_limit"]), int(row["packet_size"])) == (2, 100, 1448):
                yield row


def text_choices():
    times = defaultdict(dict)
    for row in scenario("end_to_end_results.csv"):
        dataset, algorithm = row["dataset"], row["algorithm"]
        if row["status"] != "ok" or row["integrity"] != "pass" or algorithm in times[dataset]:
            raise ValueError(f"{dataset} {algorithm} 测量失败或候选重复")
        # 1448 B 仅表示编码后的传输分片，时序压缩的逻辑分段另计。
        if row["packet_size_role"] not in {"transfer_fragment_size_after_whole_file_compression",
                                           "transfer_fragment_size_after_time_series_compression"}:
            raise ValueError(f"{dataset} {algorithm} 分片顺序不符")
        transfer_ms = int(row["compressed_size_bytes"]) * 8 / 2_000
        total = float(row["compression_time_ms"]) + transfer_ms + float(row["decompression_time_ms"])
        if not isclose(total, float(row["T_total_ms"]), abs_tol=1e-6):
            raise ValueError(f"{dataset} {algorithm} 总时延不符")
        times[dataset][algorithm] = total

    choices = {}
    for row in scenario("best_algorithm_by_scenario.csv"):
        dataset = row["dataset"]
        stream = dataset.split("_")[0]
        if stream in choices or set(times[dataset]) != CANDIDATES:
            raise ValueError(f"{dataset} 最优记录重复或缺少历史五算法数据")
        best = min(times[dataset], key=times[dataset].get)
        same_time = isclose(times[dataset][best], float(row["best_T_total_ms"]), abs_tol=1e-6)
        if best != row["best_algorithm"] or not same_time:
            raise ValueError(f"{dataset} 复算最优方案 {best} 或其时延与选型表不符")
        if best not in CODECS:
            raise ValueError(f"{dataset} 复算为 {best}，第六章未使用该方案")
        choices[stream] = CODECS[best]
    if set(choices) != {"D1", "D2", "D3", "D4"} or len(times) != 4:
        raise ValueError("历史选型表应含 D1 至 D4 四类数据")
    return choices


def video_choices():
    report = VIDEO.read_text(encoding="utf-8")
    section = report.partition("#### 5.6.1 Host-16C-unlimitedV")[2].split("\n#### ", 1)[0]
    table = [[cell.strip() for cell in line.strip("|").split("|")]
             for line in section.splitlines() if line.startswith("|")]
    if not table or table[0][0] != "文件名" or "2 Mbps 最优" not in table[0]:
        raise ValueError("视频报告第 5.6.1 节缺少 2 Mbps 列")
    column = table[0].index("2 Mbps 最优")
    choices = {row[0]: row[column].split()[0] for row in table[2:]}
    if len(choices) != 9 or len(table[2:]) != 9:
        raise ValueError("不限额主机的选型表应含九个不同视频文件")
    return choices


def verify_codec_sources(prepared=HERE / "prepared"):
    expected = {**text_choices(), **video_choices()}
    actual = defaultdict(set)
    for row in json.loads((prepared / "codec-measurements.json").read_text(encoding="utf-8")):
        stream = row["stream"]
        if stream != "I1":
            key = Path(row["source"]).name if stream == "V1" else stream
            actual[key].add(row["algorithm"])
    for key in sorted(set(actual) | set(expected)):
        if key not in expected or actual[key] != {expected[key]}:
            raise ValueError(f"{key} 选型表为 {expected.get(key)}，系统清单为 {sorted(actual[key])}")
    print(SOURCE_NOTE, flush=True)
    print("PASS  历史 CD 五算法明细复算通过，4 类文本与 9 段视频选型均与系统清单一致。", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, default=HERE / "prepared")
    verify_codec_sources(parser.parse_args().prepared)
