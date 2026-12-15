# 表 3-7 的 XGBoost 模型

[第 3 章模型对照](../../01_adaptive_protocol_selection/reports/adaptive_protocol_selection_report.md)和第 6 章系统消融共用本目录。精调采用 220 棵树、最大深度 11、学习率 0.04、样本与特征采样率各 0.85。原精调保存了[指标](provenance/historical-metrics.csv)。当前模型按相同数据、划分及参数重新训练并导出，使用 4 个 CPU 线程。

- [标签分布](data/dataset-summary.md)和[训练表](data/jittered-training-samples-12000.csv)对应种子 2028。文件 `data/real-anchors-4000.csv` 沿用 4,000 个计划条件的命名，实际有 3,999 条完整记录。
- [模型元数据](model/metadata.json)记录版本、样本哈希与类别编号。[样本划分](model/split.csv)包含 7,200 条训练数据、2,400 条测试数据，按样本标签分层。
- `model/xgboost.json` 需与 `model/preprocessor.joblib` 配套使用。系统消融准备脚本直接读取这两个文件及 `model/metadata.json`。完整模型 `model/pipeline.joblib` 用于交叉验证两种加载方式的预测一致性。

从仓库根目录运行。建议使用独立环境，模型原始导出环境为 Python 3.13.11。仅加载可信来源的 joblib 文件。

```bash
f=04_ablation_experiments/xgboost_features
mkdir -p runs
python3.13 -m venv runs/.venv-xgboost
source runs/.venv-xgboost/bin/activate
python -m pip install -r "$f/requirements.txt"
python "$f/run.py" verify
```

校验包括训练表的 SHA-256、两种加载方式的预测概率和归档测试指标。如需重训并导出到独立目录，可运行 `python "$f/run.py" export --output-dir "$PWD/runs/protocol-xgboost"`。该命令默认保留随仓库提供的模型。
