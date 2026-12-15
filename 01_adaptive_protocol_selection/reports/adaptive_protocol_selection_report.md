# 自适应协议选择实验报告

本实验对应技术报告第 3 章及第 7.2 节。观测对象为边缘节点到岸端的链路。下列命令均在仓库根目录运行。仅核验归档结果时，可直接使用[样本生成和训练命令](../README.md)。

## 1. 协议评测与场景数

每个条件分别测量 TCP CUBIC、TCP BBR 和 QUIC BBR，发送持续 2 秒，文件总量不设上限。随机应用块大小和发送间隔按指定范围采样。

| 维度 | 取值 |
|---|---|
| 往返时延（ms） | 80、150 |
| 瓶颈带宽（Mbps） | 0.2、0.3、0.5、0.75、1、1.5、2、3、4、5 |
| 丢包率（%） | 0.2、0.5、1、2、4、6、8、12、16、20 |
| 应用块大小（B） | 128–512、256–1,024、512–1,448、1,024–2,048、1,448–4,096 |
| 发送间隔（ms） | 1–5、5–20、20–80、80–200 |

五个维度组合为 4,000 个条件，三种协议共 12,000 次测量。原实验一次 QUIC 超时，保留[3,999 条完整记录](../sample_results/protocol_evaluation/real-anchor-labels-random-interval.csv)。按发送间隔从短到长分别为 999、1,000、1,000、1,000 条。新仿真以实际完成数为准。

## 2. 标签和增强样本

三个协议均成功测量的条件才参与比较。最高吞吐率对应的协议为标签，三者全为零记作 `NO_DELIVERY`。并列时依次优先 TCP CUBIC、TCP BBR、QUIC BBR，使标签与归档顺序一致。按种子 2028 对完整记录进行扰动并估计各协议的吞吐率，得到 12,000 条派生样本。这些样本共享底层仿真记录。

| 标签 | 完整记录 | 派生样本 |
|---|---:|---:|
| TCP CUBIC | 428 | 1,317 |
| TCP BBR | 551 | 1,909 |
| QUIC BBR | 2,220 | 6,374 |
| 均未交付 | 800 | 2,400 |

在 9,600 条有效派生样本上，使用种子 42 按标签分层，训练 7,200 条、测试 2,400 条。表 3-6 的特征保留环境和业务兼容字段。[模型元数据](../../04_ablation_experiments/xgboost_features/model/metadata.json)列出字段、预处理和列顺序。

## 3. 表 3-7 的指标来源

[表 3-7 数据](../sample_results/model_results/table-3-7.csv)由两批同一划分的测量按列选取，保留原始数值。XGBoost 使用[精调测量](../../04_ablation_experiments/xgboost_features/provenance/historical-metrics.csv)的 XGBoost-Fine 行，另外九行取自[普通模型和固定策略测量](../sample_results/model_results/model-metrics.csv)。该文件只保留表 3-7 使用的九行。统一训练入口直接采用精调后参数，无需再次搜索。

| 模型或策略 | 准确率 | Macro F1 | Macro AUC | 加权 AUC | 选择吞吐率（Mbps） | 最优吞吐率差（Mbps） |
|---|---:|---:|---:|---:|---:|---:|
| XGBoost | 0.883 | 0.812 | 0.966 | 0.974 | 0.479 | 0.013 |
| LightGBM | 0.880 | 0.806 | 0.963 | 0.972 | 0.478 | 0.014 |
| Random Forest | 0.865 | 0.802 | 0.959 | 0.967 | 0.477 | 0.016 |
| CatBoost | 0.867 | 0.795 | 0.958 | 0.966 | 0.476 | 0.017 |
| TinyMLP | 0.839 | 0.753 | 0.935 | 0.945 | 0.472 | 0.020 |
| Linear SVM | 0.781 | 0.699 | 0.900 | 0.909 | 0.467 | 0.025 |
| 岭回归 | 0.471 | 0.401 | 0.704 | 0.720 | 0.455 | 0.037 |
| 固定 TCP CUBIC | 0.137 | 0.080 | 0.500 | 0.500 | 0.307 | 0.186 |
| 固定 TCP BBR | 0.199 | 0.111 | 0.500 | 0.500 | 0.423 | 0.069 |
| 固定 QUIC BBR | 0.664 | 0.266 | 0.500 | 0.500 | 0.386 | 0.106 |

各方法共用同一组测试样本。最优吞吐率差按逐行最大吞吐率减所选协议吞吐率后求均值。训练集和测试集共有 1,780 个重复锚点 ID，这些结果只反映按样本行划分的性能。

## 4. 准备 TCP 仿真程序

准备包含 `./ns3` 的 ns-3-dev 工程，将 `NS3_ROOT` 替换为本机路径。脚本使用 `build/scratch/ns3-dev-tcp-exp-default`。

```bash
export NS3_ROOT=/path/to/ns-3-dev
cp 01_adaptive_protocol_selection/ns3_source/tcp-exp.cc "$NS3_ROOT/scratch/tcp-exp.cc"
(cd "$NS3_ROOT" && ./ns3 configure --enable-examples --enable-tests && ./ns3 build tcp-exp)
```

## 5. 准备输出目录

```bash
mkdir -p runs
out=$(mktemp -d "$PWD/runs/protocol.XXXXXXXX")
```

## 6. 准备 Python 环境

使用根目录 `requirements.txt` 安装训练依赖。macOS 上 XGBoost 和 LightGBM 需要 OpenMP 运行库。若只核对精调后的模型，可按[模型说明](../../04_ablation_experiments/xgboost_features/README.md)使用单独的固定版本环境。

## 7. 准备 QUIC 仿真程序

另备带 QUIC BBR 模块的 ns-3.32 工程。在 `contrib/quic/examples/wscript` 中沿用已有 bulksend 示例的模块依赖，注册可执行目标 `quic-variants-comparison-random-interval`，源文件使用[随机间隔示例](../ns3_source/quic-random-interval-source.cc)。若该工程已具备此目标，请核对其源码。启用示例后构建。

```bash
export NS3_QUIC_ROOT=/path/to/ns-3.32
cp 01_adaptive_protocol_selection/ns3_source/quic-random-interval-source.cc \
    "$NS3_QUIC_ROOT/contrib/quic/examples/quic-variants-comparison-random-interval.cc"
(cd "$NS3_QUIC_ROOT" && ./waf configure --enable-examples --disable-python --disable-werror && ./waf build)
```

检查 `build/contrib/quic/examples/` 下是否包含 `ns3.32-quic-variants-comparison-bulksend-debug` 和 `ns3.32-quic-variants-comparison-random-interval-debug`。第 6 章系统消融使用另一套 ns-3.42 工程。

## 8. 从新仿真到模型对照

在同一终端按顺序执行。标签生成器读取逐协议表，增强程序读取标签表，训练程序读取增强样本。各步使用绝对路径，便于核对数据版本。

```bash
bash scripts/protocol-evaluation.sh --output-dir "$out/eval"
bash scripts/protocol-labels.sh \
    --input "$out/eval/protocol-evaluation-results.csv" \
    --output "$out/eval/real-anchor-labels-random-interval.csv"
bash scripts/protocol-training-data.sh \
    --anchor-input "$out/eval/real-anchor-labels-random-interval.csv" \
    --output-dir "$out/data" --samples 12000 --seed 2028
bash scripts/protocol-model-training.sh \
    --input "$out/data/jittered-training-samples-12000.csv" \
    --output-dir "$out/models" --max-rows 12000 --seed 42 --test-ratio 0.25
```

检查 `$out/data/dataset-summary.md` 的数量和分布，以及 `$out/models/model-metrics.csv` 的十行指标。新测量、软件版本和线程设置都可能影响结果。
