# 系统消融实验报告

[五种子报告](system_ablation_final_rto_fixed_five_seeds_report.md)汇总 8 组 × 5 个种子的系统实验。复算可从[逐种子汇总](../results/final_five_seeds/per-seed-summary.csv)或[运行轨迹](../results/final_five_seeds/README.md)开始。

- 表 6-1 使用[五种子汇总](../results/final_five_seeds/five-seed-aggregate.csv)中成功送达率、已确认丢失率、待完成率和受限平均送达时间的均值及样本标准差。图 6 取其中的成功送达率、已确认丢失率与时间均值。
- 表 6-2 使用同一 CSV 的 `success_delivery_pct_mean`。从完整系统移除模块后的下降幅度为 `FULL − WO_*`，从基础组加入模块后的提升幅度为 `ADD_* − BASELINE`。均以百分点表示，先按原始精度作差再取三位小数。
- [复现说明](../system_20260928/README.md)列出输入、模型、传输程序和验证命令。
