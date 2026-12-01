# ashare_sequoia_x_screeners_failureprove

**GitHub 上 6,800 多星的A股选股工具 Sequoia-X 的 6 个收盘选股策略（海龟突破、均线放量、高窄旗形、涨停洗盘、上升趋势跌停、RPS 突破）：按它的名单次日开盘买，全部失败。** 属于 [A股量化失败合集 ashare-failure-archive](https://github.com/runningshark/ashare-failure-archive)。

| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |
|---|---|---|---|---|---|
| 61 | H01 | Sequoia-X 海龟突破：收盘突破前 20 日最高价、成交额过亿、收阳且收涨，次日开盘买，持有 5 天 | 确认失败（显著为负） | 每笔超出随手进场 −1.40%（t = −18.39）；训练段 / 验证段 t −12.64 / −13.71 | [详情](reports/H01_sequoia_turtle_breakout.md) |
| 62 | H02 | Sequoia-X 均线放量：5 日均线上穿 20 日均线、当天放量 1.5 倍，次日开盘买，持有 5 天 | 确认失败（显著为负） | 每笔超出随手进场 −0.91%（t = −15.40）；训练段 / 验证段 t −11.50 / −10.48 | [详情](reports/H02_sequoia_ma_volume.md) |
| 63 | H03 | Sequoia-X 高窄旗形：40 天涨 60% 以上、最近 10 天振幅 15% 以内、缩量，次日开盘买，持有 5 天 | 确认失败（为负） | 每笔超出随手进场 −0.23%（t = −1.32）；训练段 / 验证段 t −0.85 / −1.02 | [详情](reports/H03_sequoia_high_tight_flag.md) |
| 64 | H04 | Sequoia-X 涨停洗盘：昨天涨停、今天放量收阴但最低价不破昨收，次日开盘买，持有 5 天 | 确认失败（显著为负） | 每笔超出随手进场 −1.30%（t = −8.00）；训练段 / 验证段 t −8.44 / −4.05 | [详情](reports/H04_sequoia_limit_up_shakeout.md) |
| 65 | H05 | Sequoia-X 上升趋势跌停：20 日均线在 60 日均线之上、今天放量跌停，次日开盘买，持有 5 天 | 确认失败（显著为负） | 每笔超出随手进场 −2.45%（t = −13.74）；训练段 / 验证段 t −5.49 / −12.93 | [详情](reports/H05_sequoia_uptrend_limit_down.md) |
| 66 | H06 | Sequoia-X RPS 突破：120 日涨幅排名前 10%、收盘在 120 日最高价的 90% 以上，次日开盘买，持有 5 天 | 确认失败（显著为负） | 每笔超出随手进场 −0.81%（t = −8.85）；训练段 / 验证段 t −7.18 / −5.48 | [详情](reports/H06_sequoia_rps_breakout.md) |

- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；档案：[reports/](reports/)；登记和代码在 `r8/`（引擎沿用前几轮）
- 数据约 570 MB，不随仓库转发，`py verify.py` 第一次运行时自动下载固定版本并核对 SHA-256

```bash
git clone https://github.com/runningshark/ashare_sequoia_x_screeners_failureprove
cd ashare_sequoia_x_screeners_failureprove
pip install numpy pandas
py verify.py
```

不构成任何投资建议。
