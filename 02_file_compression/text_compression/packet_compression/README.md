# 先分片后压缩复现

本目录恢复历史实验 A。[实验报告](experiment_report.md)列出逐包测量及与批量压缩的对照。[第六章](../../../04_ablation_experiments/system_20260928/README.md#压缩算法来源)沿用历史 CD 批量实验的选型。第四章七算法的运行方式见[上级目录](../README.md)。

## 核对归档

从仓库根目录执行。仅需 Python 3.12 标准库和 Bash。程序从 [6 份原文](../../../data/text_files/) 重新分包，用已保存的处理耗时和字节数计算时延，核对 [4 份原始结果表](../../../data/compression_reference_results/compression_experiment_formal_cpu100/)。该命令只读，不重新计时。

```bash
bash scripts/text-packet-compression.sh --verify-only
```

## 重新运行

[实验脚本](code/run_edge_compression_experiment.py)使用 PyArrow 完成 Parquet 编解码。已安装第四章七算法依赖的环境可直接使用。以下命令先用 Python 后端在每组前两个包上测试五种算法。

```bash
python3 -m pip install pyarrow
bash scripts/text-packet-compression.sh --numeric-codec-backend python --max-packets 2
```

归档中 Gorilla 和 Chimp 使用 [Rust 实现](code/native_codecs/ocean_numeric_codec/src/main.rs)。安装 Cargo 后执行以下命令，全量运行与归档相同的配置。

```bash
codec=02_file_compression/text_compression/packet_compression/code/native_codecs/ocean_numeric_codec
cargo build --release --locked --manifest-path "$codec/Cargo.toml"
bash scripts/text-packet-compression.sh --numeric-codec-backend native \
  --packet-sizes 512,1448,4096 --bandwidths-mbps 2,4,10 --cpu-limit-label 100 --repeats 1
```

没有 Rust 环境时可用 `--numeric-codec-backend python` 运行完整数据。默认的 `auto` 优先使用已编译的程序。不同后端和硬件的耗时不能直接互换。`--cpu-limit-label` 只记录实验标签，CPU 配额由运行环境设置。

每次运行默认写入独立的 `runs/text-packet-compression.*`。可通过 `--output-dir` 指定新目录，或用 `--summary-only` 只生成分包统计。`OCEAN_DATA_DIR` 可指向含 `text_files/` 的数据根目录。
