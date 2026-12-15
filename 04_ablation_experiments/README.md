# 第 6 章 · 系统消融

保留完整系统、基础组、三个单模块移除组和三个单模块加入组。每组使用种子 31–35，合计 40 次运行。模型沿用第 3 章的[精调模型](xgboost_features/model/)，供生成协议预测使用。

| 复核内容 | 入口 |
|---|---|
| 压缩算法来源 | [文本五算法历史选型、视频附表 3 和图片参数](system_20260928/README.md#压缩算法来源) · [独立核验脚本](system_20260928/verify_codec_sources.py) |
| 表 6-1 和图 6 的八组结果 | [实验报告](reports/system_ablation_final_rto_fixed_five_seeds_report.md) · [未舍入的五种子汇总](results/final_five_seeds/five-seed-aggregate.csv) |
| 表 6-2 的单模块对照 | [各组送达率及计算方法](reports/README.md) |
| 40 次原始结果与来源 | [结果索引](results/final_five_seeds/README.md) · [逐种子汇总](results/final_five_seeds/per-seed-summary.csv) |
| 运行、重新汇总、输入恢复 | [复现说明](system_20260928/README.md) |

在仓库根目录运行 `bash scripts/system-ablation-five-seeds.sh --verify-only`，用 Python 标准库核对归档的压缩算法来源、现有逐文件轨迹、时序、字节守恒和协议选择。此步骤无需 ns-3、视频或模型环境。

用 `python3 04_ablation_experiments/system_20260928/verify_report_tables.py` 从 40 份逐文件 CSV 复算表 6-1、表 6-2 和分类送达率。程序只读取归档，可用 `--results` 指定另一次运行。详见[参数和结果边界](reports/system_ablation_final_rto_fixed_five_seeds_report.md)。

本章缓存以完整文件为单位，第 5 章以 UDP 分块为单位。完整系统在这批负载上始终选择 QUIC BBR，结果无法单独证明动态切换协议的收益。
