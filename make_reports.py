# -*- coding: utf-8 -*-
"""从 r1/results/results1.json 生成 reports/、FAILURE_REPORT.md、README.md 和 expected.json。数字全部从结果文件读，不手填。"""
import json, os

H = os.path.dirname(os.path.abspath(__file__))
REPO = "https://github.com/runningshark/ashare_sequoia_x_screeners_failureprove"
ARCH = "https://github.com/runningshark/ashare-failure-archive"
R = json.load(open(os.path.join(H, "r8", "results", "results8.json"), encoding="utf-8"))

META = {
 "H01": ("sequoia_turtle_breakout", "Sequoia-X 海龟突破：收盘突破前 20 日最高价、成交额过亿、收阳且收涨，次日开盘买，持有 5 天",
         "Sequoia-X（sngyai/Sequoia-X，GitHub 6,800 多星的“收盘后自动选股”工具，提交 444c0db）的 TurtleTrade 策略（README 写作“海龟突破：20日新高 + 成交额过亿 + 阳线防诱多”）。",
         ["不扣成本也跑输随手进场（{mean_cost0}，t = {t_cost0}）：每笔毛收益 {gross}，同期随手买 {bench}。",
          "持有 10 天、20 天更差（{v_持有 10 天}、{v_持有 20 天}）。“阳线防诱多”的过滤没有改变突破追高在A股是负的这件事（和第一轮的 A05 放量突破一样）。"]),
 "H02": ("sequoia_ma_volume", "Sequoia-X 均线放量：5 日均线上穿 20 日均线、当天放量 1.5 倍，次日开盘买，持有 5 天",
         "Sequoia-X（sngyai/Sequoia-X，GitHub 6,800 多星的“收盘后自动选股”工具，提交 444c0db）的 MaVolume 策略。",
         ["每笔超出随手进场 {mean}（t = {t}）：比不带放量的均线金叉（第一轮 A07，−1.22%）好一点，仍然显著为负。",
          "持有 10 天、20 天更差。胜率 {win}，中位数每笔 {med}。"]),
 "H03": ("sequoia_high_tight_flag", "Sequoia-X 高窄旗形：40 天涨 60% 以上、最近 10 天振幅 15% 以内、缩量，次日开盘买，持有 5 天",
         "Sequoia-X（sngyai/Sequoia-X，GitHub 6,800 多星的“收盘后自动选股”工具，提交 444c0db）的 HighTightFlag 策略（欧奈尔的“高而窄的旗形”）。",
         ["六条里最好的一条，但也只是零附近：每笔超出随手进场 {mean}（t = {t}），不扣成本 {mean_cost0}。",
          "持有 10 天 {v_持有 10 天}（t {v_t_持有 10 天}）、20 天 {v_持有 20 天}（t {v_t_持有 20 天}），都不显著。"]),
 "H04": ("sequoia_limit_up_shakeout", "Sequoia-X 涨停洗盘：昨天涨停、今天放量收阴但最低价不破昨收，次日开盘买，持有 5 天",
         "Sequoia-X（sngyai/Sequoia-X，GitHub 6,800 多星的“收盘后自动选股”工具，提交 444c0db）的 LimitUpShakeout 策略（“涨停洗盘回踩确认”）。",
         ["每笔超出随手进场 {mean}（t = {t}），胜率 {win}：放量收阴多半是出货，不是洗盘。",
          "持有越久越差（20 天 {v_持有 20 天}）。"]),
 "H05": ("sequoia_uptrend_limit_down", "Sequoia-X 上升趋势跌停：20 日均线在 60 日均线之上、今天放量跌停，次日开盘买，持有 5 天",
         "Sequoia-X（sngyai/Sequoia-X，GitHub 6,800 多星的“收盘后自动选股”工具，提交 444c0db）的 UptrendLimitDown 策略（“趋势中放量跌停，捕捉错杀机会”）。",
         ["六条里最差：每笔超出随手进场 {mean}（t = {t}），胜率 {win}。上升趋势里的放量跌停不是错杀，之后继续跑输。",
          "持有 20 天跑输 {v_持有 20 天}。和第一轮的 A04 跌停抄底结论一样。"]),
 "H06": ("sequoia_rps_breakout", "Sequoia-X RPS 突破：120 日涨幅排名前 10%、收盘在 120 日最高价的 90% 以上，次日开盘买，持有 5 天",
         "Sequoia-X（sngyai/Sequoia-X，GitHub 6,800 多星的“收盘后自动选股”工具，提交 444c0db）的 RpsBreakout 策略（“RPS 极强动量突破”）。",
         ["每笔超出随手进场 {mean}（t = {t}），不扣成本也是 {mean_cost0}：A股里追强势股是负的（和第一轮的 A10 动量、A11 新高一样）。",
          "持有 10 天、20 天也都为负。"]),
}
REMAIN = {}
EXTRA = {}
KIND_NAME = {"event": "事件类", "xsec": "横截面类", "index": "指数类"}
CRIT = {"event": ["扣成本后 t ≥ 3.1", "训练段、验证段 t 都 ≥ 2", "成本翻倍后 t ≥ 2", "变体全部为正"]}
CRIT["xsec"] = CRIT["event"]; CRIT["index"] = CRIT["event"] + ["平移检验 p ≤ 0.01"]


def pct(x, d=2, plus=True):
    s = ("%+." + str(d) + "f%%") % (100 * x) if plus else ("%." + str(d) + "f%%") % (100 * x)
    return s.replace("-", "−")


def tf(x): return ("%.2f" % x).replace("-", "−")


def headline(k, v):
    if v["kind"] == "event":
        s = "每笔超出随手进场 %s（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    elif v["kind"] == "xsec":
        s = "扣成本后超出等权全市场 %s/年（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    elif k == "D06":
        s = "扣成本后对沪深300 回归的超额 %s/年（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    else:
        s = "择时超额 %s/年（t = %s）" % (pct(v["mean"]), tf(v["t"]))
    s += "；训练段 / 验证段 t %s / %s" % (tf(v["t_train"]), tf(v["t_val"]))
    if "shift_p" in v: s += "；平移检验 p = %.3f" % v["shift_p"]
    return s


def tag(k, v):
    if v["t"] <= -2: return "确认失败（显著为负）"
    if v["mean"] < 0: return "确认失败（为负）"
    if v["t_val"] < 0: return "确认失败（验证段为负）"
    return "确认失败（不显著）"


def fmtdict(k, v):
    f = {}
    for kk, x in v.items():
        if isinstance(x, float):
            if kk in ("t", "t_train", "t_val", "t_cost2", "t_cost0", "beta"): f[kk] = tf(x)
            elif kk == "shift_p": f[kk] = "%.3f" % x
            elif kk == "turnover": f[kk] = "%.0f" % x
            elif kk in ("win", "exposure"): f[kk] = pct(x, 0, False)
            elif kk in ("gross_on", "gross_day"): f[kk] = pct(x)
            else: f[kk] = pct(x)
    f["med"] = pct(v.get("med_net", 0))
    if v["kind"] != "event":
        for kk in ("mean", "mean_train", "mean_val", "mean_cost0"): f[kk] += "/年"
    for name, z in v["variants"].items():
        f["v_" + name] = pct(z["mean"]) + ("/年" if v["kind"] != "event" else "")
        f["v_t_" + name] = tf(z["t"])
    return f


def table(k, v):
    rows = []
    if v["kind"] == "event":
        rows += [("每笔超出随手进场（按进场日平均）", "**%s**（t = %s）" % (pct(v["mean"]), tf(v["t"]))),
                 ("训练段 / 验证段", "%s（t %s）/ %s（t %s）" % (pct(v["mean_train"]), tf(v["t_train"]), pct(v["mean_val"]), tf(v["t_val"]))),
                 ("每笔净收益（扣成本）", "平均 %s，中位数 %s" % (pct(v["net"]), pct(v["med_net"]))),
                 ("不扣成本 / 同期随手进场", "%s / %s" % (pct(v["gross"]), pct(v["bench"]))),
                 ("胜率（净收益 > 0）", pct(v["win"], 1, False)),
                 ("交易笔数 / 有交易的天数", "%d / %d" % (v["n"], v["days"]))]
    elif v["kind"] == "xsec":
        rows += [("扣成本后超出等权全市场", "**%s/年**（t = %s）" % (pct(v["mean"]), tf(v["t"]))),
                 ("训练段 / 验证段", "%s（t %s）/ %s（t %s）" % (pct(v["mean_train"]), tf(v["t_train"]), pct(v["mean_val"]), tf(v["t_val"]))),
                 ("扣成本后年化 / 等权全市场", "%s / %s" % (pct(v["ann"]), pct(v["bench_ann"]))),
                 ("最大回撤", pct(v["mdd"], 1)),
                 ("每年换手（单边）", "%.1f 倍" % v["turnover"])]
    else:
        rows += [("择时超额（对指数回归的截距）", "**%s/年**（t = %s）" % (pct(v["mean"]), tf(v["t"]))),
                 ("训练段 / 验证段", "%s（t %s）/ %s（t %s）" % (pct(v["mean_train"]), tf(v["t_train"]), pct(v["mean_val"]), tf(v["t_val"]))),
                 ("年化 / 一直持有", "%s / %s" % (pct(v["ann"]), pct(v["idx_ann"]))),
                 ("最大回撤 / 一直持有", "%s / %s" % (pct(v["mdd"], 1), pct(v["idx_mdd"], 1))),
                 ("平均仓位", pct(v["exposure"], 1, False))]
        if "shift_p" in v: rows.append(("平移检验", "p = %.3f" % v["shift_p"]))
    unit0 = "" if v["kind"] == "event" else "/年"
    rows.append(("不扣成本 / 成本翻倍", "%s%s（t %s）/ t %s" % (pct(v["mean_cost0"]), unit0, tf(v["t_cost0"]), tf(v["t_cost2"]))))
    unit = "" if v["kind"] == "event" else "/年"
    rows.append(("邻近变体", "；".join("%s %s%s（t %s）" % (n, pct(z["mean"]), unit, tf(z["t"])) for n, z in v["variants"].items())))
    return "| 项目 | 复核结果 |\n|---|---|\n" + "\n".join("| %s | %s |" % r for r in rows)


def method(v):
    if v["kind"] == "event":
        return ("明天开盘买、按持有期开盘卖（开盘涨停的买不进，开盘跌停或停牌的卖不出、顺延）。每笔交易扣成本后的收益，减去同一段时间（同样的开盘到开盘）全股票池等权的收益，叫“超出随手进场”。同一天进场的几笔先平均，"
                "再对每天的平均值算均值和 Newey-West 10 阶 t。")
    if v["kind"] == "xsec":
        return ("月末（或周末）收盘排序，下一个交易日开盘调仓，只做多一组、等权；停牌和开盘跌停的卖不出、开盘涨停的买不进。"
                "每天扣成本后的收益减去全股票池等权的收益，均值和 Newey-West 10 阶 t，年化按 244 天。")
    return (("中证1000" if v.get("code") == "sh000852" else "沪深300") + " 收盘点位，收盘出信号、按收盘成交，ETF 成本每边 0.05%。策略每天净收益对同一个指数每天收益回归的截距（年化 244 天），"
            "Newey-West 10 阶 t" + ("；平移检验：仓位序列循环平移 1000 次，p = 平移后截距不小于真实值的比例。" if v["kind"] == "index" and "shift_p" in v else "。"))


def reasons(k, v):
    f = fmtdict(k, v); lines = [s.format(**f) for s in META[k][3]]
    names = CRIT[v["kind"]]; c = v["criteria"]
    lines.append("按登记的标准：" + "；".join(("满足" if ok else "不满足") + "“" + n + "”" for n, ok in zip(names, c)) + "。")
    return "\n".join("%d. %s" % (i + 1, s) for i, s in enumerate(lines))


CMD = "```bash\ngit clone %s\ncd ashare_sequoia_x_screeners_failureprove\npip install numpy pandas\npy verify.py\n```" % REPO


def fname(k): return "%s_%s.md" % (k, META[k][0])


def report(k, v):
    no = int(k[1:])
    txt = ["# %d · %s · %s" % (60 + int(k[1:]), k, META[k][1]), "",
           "属于 [A股量化失败合集](%s)。来自A股第八轮，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCH, "",
           "## 一句话结论", "", headline(k, v) + "。" + tag(k, v) + "。", "",
           "## 原始声称", "", "- 出处：" + META[k][2] + "选股条件逐条照抄对方代码。", "",
           "## 复核方法", "",
           "- 被检验的规则：%s。" % META[k][1],
           "- 数据：chenditc/investment_data 的 qlib 格式日线（2026-12-01 版，`r8/dl8.py` 下载并核对 SHA-256），2010-01-01 到 2026-11-30，含已退市股票；训练段到 2018 年底。",
           "- 股票池：沪深主板、创业板、科创板，上市满 60 个交易日，当天有成交。T+1；开盘涨停买不进，开盘跌停或停牌卖不出、顺延。",
           "- 成本：每边佣金 0.025% + 滑点 0.10%，卖出加印花税（2023-08-28 起 0.05%，之前 0.10%）；指数类按 ETF 每边 0.05%。",
           "- 统计（%s）：%s" % (KIND_NAME[v["kind"]], method(v)),
           "- 规则、参数、通过标准在计算任何收益之前写进了[《事先登记_A股第八轮》](../r8/事先登记_A股第八轮.md)，SHA-256 在 [r1/登记哈希.txt](../r8/登记哈希.txt)。", "",
           "## 实际数字", "", table(k, v), "",
           "## 失败原因", "", reasons(k, v), "",
           "## 剩下的东西", "", REMAIN.get(k, "没有。" if v["t"] < 2 else "见上面的变体；没有达到登记的门槛。"), "",
           "## 复现命令", "", CMD, "",
           "## 已知缺陷 / 未验证部分", "",
           "- 没有 ST 标记：ST 股的涨跌停是 5%，这里按 10% 认，ST 股“开盘涨停买不进”会认漏。",
           "- 没有市值数据，不能控制市值；滑点 0.10% 是假设，没有考虑排队和容量。",
           EXTRA.get(k, ""),
           "- 对方没有卖出规则，持有 5 天（变体 10、20 天）是这里登记的。对方用 baostock / 东方财富的数据，个别日子的价格和成交量可能和这里不完全一样。",
           "- A股合集累计登记 66 个主检验（A01–H06），t 的门槛 3.1。", "", "不构成任何投资建议。", ""]
    return "\n".join(txt)


rows = []
os.makedirs(os.path.join(H, "reports"), exist_ok=True)
for k, v in R.items():
    if v["verdict"] != "失败": continue
    open(os.path.join(H, "reports", fname(k)), "w", encoding="utf-8").write(report(k, v))
    rows.append("| %d | %s | %s | %s | %s | [详情](reports/%s) |" % (60 + int(k[1:]), k, META[k][1], tag(k, v), headline(k, v), fname(k)))
TAB = "| # | 编号 | 规则 | 结论 | 关键数字 | 档案 |\n|---|---|---|---|---|---|\n" + "\n".join(rows)
open(os.path.join(H, "r8", "table_rows.md"), "w", encoding="utf-8").write(TAB + "\n")
exp = {k: {"no": 60 + int(k[1:]), "value": v["mean"], "t": v["t"]} for k, v in R.items() if v["verdict"] == "失败"}
json.dump(exp, open(os.path.join(H, "expected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("写了 %d 份档案" % len(R))
