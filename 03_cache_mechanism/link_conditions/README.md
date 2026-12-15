# 包级缓存实验的链路输入

[链路 CSV](dynamic-link-fluctuation.csv) 使用种子 31，每 30 秒更新一次。0 至 60 分钟共有 121 个点，最后一点为终点。物理带宽固定在 2 Mbps，变化的是往返时延与丢包率。两个缓存实验均在第 23.5、42 和 60 分钟记录统计。

在仓库根目录用[生成程序](code/link_profile.py)重建输入，并与随仓库提供的文件比较。

```sh
bash scripts/cache-link-profile.sh --csv-output runs/link-profile/dynamic-link-fluctuation.csv
cmp runs/link-profile/dynamic-link-fluctuation.csv 03_cache_mechanism/link_conditions/dynamic-link-fluctuation.csv
```

可通过 `--link-csv` 或 `OCEAN_LINK_CSV` 为两个缓存实验指定链路文件。
