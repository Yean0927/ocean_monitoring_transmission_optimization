# 第 3 章　自适应协议选择

[实验报告与复现步骤](reports/adaptive_protocol_selection_report.md)涵盖 TCP CUBIC、TCP BBR、QUIC BBR 的逐条件评测、增强样本生成和七个模型与三种固定策略的对照。

| 报告位置 | 文件 |
|---|---|
| 表 3-2 至 3-4 | [3,999 条完整仿真记录](sample_results/protocol_evaluation/real-anchor-labels-random-interval.csv) |
| 表 3-5、3-6 | [标签分布](../04_ablation_experiments/xgboost_features/data/dataset-summary.md)和[训练数据](../04_ablation_experiments/xgboost_features/data/jittered-training-samples-12000.csv) |
| 表 3-7 | [按报告顺序整理的指标](sample_results/model_results/table-3-7.csv)和[精调模型](../04_ablation_experiments/xgboost_features/README.md) |

在仓库根目录执行下列命令即可用归档记录复算样本。此步骤只需 Python 标准库，通常无需安装 ns-3。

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
