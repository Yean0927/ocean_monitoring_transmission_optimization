# 第 3 章　自适应协议选择

[实验报告与复现步骤](reports/adaptive_protocol_selection_report.md)涵盖 TCP CUBIC、TCP BBR、QUIC BBR 的逐条件评测、增强样本生成和七个模型与三种固定策略的对照。

| 报告位置 | 文件 |
|---|---|
| 表 3-2 至 3-4 | [3,999 条完整仿真记录](sample_results/protocol_evaluation/real-anchor-labels-random-interval.csv) |
| 表 3-5、3-6 | [标签分布](../04_ablation_experiments/xgboost_features/data/dataset-summary.md)和[训练数据](../04_ablation_experiments/xgboost_features/data/jittered-training-samples-12000.csv) |
| 表 3-7 | [按报告顺序整理的指标](sample_results/model_results/table-3-7.csv)和[精调模型](../04_ablation_experiments/xgboost_features/README.md) |

## 按 PDF 第 7.2 节复现

从仓库根目录执行。仿真入口为 `scripts/protocol-evaluation.sh`，工程准备和环境变量见[实验报告与复现步骤](reports/adaptive_protocol_selection_report.md)。用归档数据复算时，在按 PDF 第 7.1 节激活 Python 环境后执行以下两条命令。

```bash
python3 05_datasets_and_generators/generators/build-jitter-from-real-anchors.py \
  --anchor-input 02_protocol_evaluation/sample-results/real-anchor-grid-4000-random-interval/real-anchor-labels-random-interval.csv \
  --output-dir 05_datasets_and_generators/training-data/random-interval-anchor-jitter-12000 \
  --samples 12000 \
  --seed 2028
python3 08_algorithm_docs/scripts/train-lightweight-protocol-selector.py \
  --input 05_datasets_and_generators/training-data/random-interval-anchor-jitter-12000/jittered-training-samples-12000.csv \
  --output-dir 08_algorithm_docs/results/model-results-random-interval \
  --max-rows 12000
```

这两个 Python 入口调用本章的 `dataset_generators/` 和 `ml_scripts/` 中的实现，输入和输出按 PDF 的路径解析。

## 写入独立运行目录

在仓库根目录执行下列命令即可用归档记录复算样本。此步骤只需 Python 标准库。

```bash
mkdir -p runs
out=$(mktemp -d "$PWD/runs/protocol.XXXXXXXX")
bash scripts/protocol-training-data.sh --output-dir "$out/data"
cmp "$out/data/jittered-training-samples-12000.csv" \
    04_ablation_experiments/xgboost_features/data/jittered-training-samples-12000.csv
```

安装根目录的 Python 依赖后，可沿用同一终端和输出目录重训表 3-7 的模型。精调后的超参数已固定。

```bash
bash scripts/protocol-model-training.sh \
    --input "$out/data/jittered-training-samples-12000.csv" --output-dir "$out/models"
```

## 核验归档

从仓库根目录运行以下命令。脚本用 Python 标准库核验 [12,000 次原始协议评测](sample_results/protocol_evaluation/protocol-evaluation-results.csv)、数据划分和表 3-7 的归档指标。

```bash
python3 01_adaptive_protocol_selection/verify_report.py
```
