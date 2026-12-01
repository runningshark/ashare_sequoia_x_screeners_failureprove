# -*- coding: utf-8 -*-
"""A股第三轮：py r3.py count（只数事件） / py r3.py（算全部，写 results/results3.json）
规则和判定见《事先登记_A股第三轮.md》。引擎沿用第一轮（engine1.py），收盘买卖的事件沿用第二轮（r2.py）。"""
import json, os, sys
import numpy as np
import pandas as pd
import engine1 as E1
from engine1 import P, D, T, N, VALID, UNIV, CLOSE, LASTV, STAMP, T0, idx_stats, ev_stats
from r2 import CUM_CC, split_events
from common import COMM, SLIP, ETF_SIDE, H

CODES = P["codes"]


def trades_cc(ev, cost=1.0, need_univ=True, check_up=True):
    """同第二轮：t 收盘买，计划 x0 收盘卖。新股不要求上市满 60 天（need_univ=False）；注册制上市头 5 天没有涨跌幅（check_up=False）。"""
    rows = []
    for t, j, x0 in ev:
        if t < T0 - 30 or t >= T - 1 or x0 <= t: continue
        if (need_univ and not UNIV[t, j]) or not VALID[t, j]: continue
        if check_up and P["close_up"][t, j]: continue
        x = None
        for k in range(21):
            y = x0 + k
            if y >= T: break
            if y > LASTV[j]: x, px = y, CLOSE[LASTV[j], j]; break
            if VALID[y, j] and not P["close_dn"][y, j]: x, px = y, P["close"][y, j]; break
        else:
            x, px = y, CLOSE[y, j]
        if x is None: continue
        g = px / P["close"][t, j] - 1
        net = (1 + g) * (1 - cost * (COMM + SLIP + STAMP[x])) / (1 + cost * (COMM + SLIP)) - 1
        rows.append((t, j, x, g, net, np.expm1(CUM_CC[x] - CUM_CC[t])))
    return np.array(rows) if rows else np.zeros((0, 6))


def listing_idx():
    """数据里上市日在区间内的股票：{j: 上市日在 D 里的位置}。"""
    out = {}
    for j in range(N):
        z = np.where(P["age"][:, j] == 0)[0]
        if len(z) and VALID[z[0], j]: out[j] = int(z[0])
    return out


def ipo_open_board(min_streak):
    out = []
    for j, l in listing_idx().items():
        c = CODES[j]
        reg = c.startswith("sh688") or c.startswith("sh689") or (c.startswith("sz30") and D[l] >= pd.Timestamp("2020-08-24"))
        if reg: continue
        k = l + 1; s = 0
        while k < T and VALID[k, j] and P["close_up"][k, j]: s += 1; k += 1
        if s >= min_streak and k < T and VALID[k, j]: out.append((k, j))
    return out


def ipo_reg(day, board=None):
    out = []
    for j, l in listing_idx().items():
        c = CODES[j]
        star = (c.startswith("sh688") or c.startswith("sh689")) and D[l] >= pd.Timestamp("2019-07-22")
        cy = c.startswith("sz30") and D[l] >= pd.Timestamp("2020-08-24")
        if not (star or cy): continue
        if board == "star" and not star: continue
        if board == "cy" and not cy: continue
        t = l + day - 1
        if t < T and VALID[t, j]: out.append((t, j))
    return out


def dividends(lo, hi=0.20):
    rc = pd.DataFrame(P["raw_close"]).ffill().values
    rprev = np.vstack([np.full(N, np.nan), rc[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        y = 1 - P["ref"] / rprev
    tt, jj = np.where((y >= lo) & (y < hi) & VALID)
    return list(zip(tt, jj))


# ---------------------------------------------------------------- 择时仓位：pos[t] 决定第 t+1 天的收益
NEXT = pd.DatetimeIndex(list(D[1:]) + [D[-1] + pd.Timedelta(days=1)])


def third_fridays():
    out = set()
    for y in range(2009, 2027):
        for m in range(1, 13):
            fr = [d for d in pd.date_range(pd.Timestamp(y, m, 1), periods=21) if d.weekday() == 4 and d.month == m][2]
            out.add(fr)
    return out


def expiry_pos(day_only=False, after=None):
    tf = third_fridays(); pos = np.ones(T)
    for t in range(T):
        d = NEXT[t]
        if day_only: hit = d in tf
        else: hit = (d + pd.Timedelta(days=4 - d.weekday())) in tf if d.weekday() <= 4 else False
        if hit and (after is None or d >= pd.Timestamp(after)): pos[t] = 0.0
    return pos


def month_pos(fn):
    return np.array([1.0 if fn(d) else 0.0 for d in NEXT])


def last_dec_days(n):
    s = pd.Series(np.arange(T), index=D); out = set()
    for y, g in s.groupby(D.year):
        dec = g[g.index.month == 12]
        out |= set(dec.index[-n:])
    return out


def main():
    count = len(sys.argv) > 1 and sys.argv[1] == "count"
    ob3, ob5 = ipo_open_board(3), ipo_open_board(5)
    r1, r5, r10 = ipo_reg(1), ipo_reg(5), ipo_reg(10)
    dv3, dv5 = dividends(0.03), dividends(0.05)
    if count:
        print("开板 ≥3", len(ob3), "≥5", len(ob5), "注册制首日", len(r1), "第5天", len(r5), "股息≥3%", len(dv3), "≥5%", len(dv5))
        return
    R = {}

    def run(key, mk, variants):
        st = ev_stats(mk(1.0)); st["t_cost2"] = ev_stats(mk(2.0))["t"]; z = ev_stats(mk(0.0)); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {k: {kk: ev_stats(f())[kk] for kk in ("mean", "t", "n")} for k, f in variants.items()}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], False); st["kind"] = "event"
        if key in ("C02", "C03") and st["verdict"] == "通过": st["verdict"] = "待观察"
        R[key] = st
        print(key, st["verdict"], "超额 %+.3f%% t %.2f n %d" % (100 * st["mean"], st["t"], st["n"]), flush=True)

    run("C01", lambda c: trades_cc([(t, j, t + 20) for t, j in ob3], c, need_univ=False),
        {"持有 5 天": lambda: trades_cc([(t, j, t + 5) for t, j in ob3], need_univ=False),
         "至少 5 个涨停": lambda: trades_cc([(t, j, t + 20) for t, j in ob5], need_univ=False)})
    reg = dict(need_univ=False, check_up=False)
    run("C02", lambda c: trades_cc([(t, j, t + 20) for t, j in r1], c, **reg),
        {"持有 60 天": lambda: trades_cc([(t, j, t + 60) for t, j in r1], **reg),
         "只看科创板": lambda: trades_cc([(t, j, t + 20) for t, j in ipo_reg(1, "star")], **reg),
         "只看创业板": lambda: trades_cc([(t, j, t + 20) for t, j in ipo_reg(1, "cy")], **reg)})
    run("C03", lambda c: trades_cc([(t, j, t + 20) for t, j in r5], c, **reg),
        {"持有 60 天": lambda: trades_cc([(t, j, t + 60) for t, j in r5], **reg),
         "第 10 天买": lambda: trades_cc([(t, j, t + 20) for t, j in r10], need_univ=False)})
    run("C04", lambda c: trades_cc([(x, j, x + 20) for x, j in dv3], c),
        {"股息率 ≥ 5%": lambda: trades_cc([(x, j, x + 20) for x, j in dv5]),
         "持有 5 天": lambda: trades_cc([(x, j, x + 5) for x, j in dv3])})
    run("C05", lambda c: trades_cc([(x - 5, j, x - 1) for x, j in dv3], c),
        {"之前第 10 天买": lambda: trades_cc([(x - 10, j, x - 1) for x, j in dv3]),
         "股息率 ≥ 5%": lambda: trades_cc([(x - 5, j, x - 1) for x, j in dv5])})

    def ix(key, pos, code, variants):
        st = idx_stats(pos, code); st["t_cost2"] = idx_stats(pos, code, side=2 * ETF_SIDE, shift=False)["t"]
        z = idx_stats(pos, code, side=0.0, shift=False); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {k: {kk: idx_stats(*f(), shift=False)[kk] for kk in ("mean", "t")} for k, f in variants.items()}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], True); st["kind"] = "index"; st["code"] = code; R[key] = st
        print(key, st["verdict"], "择时超额 %+.2f%%/年 t %.2f p %s" % (100 * st["mean"], st["t"], st.get("shift_p")), flush=True)

    hs, z5, zz = "sh000300", "sh000905", "sh000852"
    ix("C06", expiry_pos(), hs, {"只空交割日": lambda: (expiry_pos(True), hs), "中证500": lambda: (expiry_pos(), z5),
                                 "2015 年 9 月以后": lambda: (expiry_pos(after="2015-09-07"), hs)})
    jan = lambda d: d.month == 1
    ix("C07", month_pos(jan), zz, {"中证500": lambda: (month_pos(jan), z5),
                                   "12 月 15 日起": lambda: (month_pos(lambda d: d.month == 1 or (d.month == 12 and d.day >= 15)), zz)})
    ix("C08", month_pos(lambda d: d.month != 4), zz, {"中证500": lambda: (month_pos(lambda d: d.month != 4), z5),
                                                      "只空下半月": lambda: (month_pos(lambda d: not (d.month == 4 and d.day >= 16)), zz)})
    l10, l5 = last_dec_days(10), last_dec_days(5)
    ix("C09", month_pos(lambda d: d in l10), zz, {"最后 5 天": lambda: (month_pos(lambda d: d in l5), zz),
                                                  "沪深300": lambda: (month_pos(lambda d: d in l10), hs)})
    os.makedirs(os.path.join(H, "results"), exist_ok=True)
    json.dump(R, open(os.path.join(H, "results", "results3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
