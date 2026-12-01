# -*- coding: utf-8 -*-
"""A股第二轮：py r2.py count（只数事件） / py r2.py（算全部，写 results/results2.json）
规则和判定见《事先登记_A股第二轮.md》。引擎（成本、涨跌停、统计量）沿用第一轮，见 engine1.py。"""
import json, os, sys
import numpy as np
import pandas as pd
import engine1 as E1
from engine1 import P, D, T, N, VALID, UNIV, CLOSE, LASTV, STAMP, T0, idx_stats, ev_stats
from common import COMM, SLIP, ETF_SIDE, H, Q

THR = 3.0
with np.errstate(invalid="ignore"):
    CUM_CC = np.concatenate([[0.0], np.cumsum(np.log1p(E1.BENCH_CC))])
CODE_IX = {c: j for j, c in enumerate(P["codes"])}
CAL = pd.DatetimeIndex(P["cal_all"])


def first_after(ts):
    i = np.searchsorted(D, ts); return int(i) if i < T else None


# ---------------------------------------------------------------- 收盘买、收盘卖
def trades_cc(ev, cost=1.0):
    """ev: [(t, j, x0)]：t 收盘买，计划 x0 收盘卖。"""
    rows = []
    for t, j, x0 in ev:
        if t < T0 - 30 or t >= T - 1 or x0 <= t: continue
        if not UNIV[t, j] or P["close_up"][t, j]: continue          # 收在涨停买不进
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
        b = np.expm1(CUM_CC[x] - CUM_CC[t])
        rows.append((t, j, x, g, net, b))
    return np.array(rows) if rows else np.zeros((0, 6))


# ---------------------------------------------------------------- 指数调样
def review_days():
    out = []
    for y in range(2009, 2027):
        for m in range(1, 13):
            if (y, m) <= (2013, 7) and m in (1, 7):
                e = first_after(pd.Timestamp(y, m, 1))
            elif (y, m) >= (2013, 12) and m in (6, 12):
                fr = [d for d in pd.date_range(pd.Timestamp(y, m, 1), periods=14) if d.weekday() == 4][1]
                e = first_after(fr + pd.Timedelta(days=1))
            else:
                continue
            if e is not None and e > 0 and D[e].month == m and e < T - 1 and D[e] <= pd.Timestamp("2026-11-30"):
                out.append(e)
    return out


def members(ix):
    m = pd.read_csv(os.path.join(Q, "instruments", ix + ".txt"), sep="\t", header=None, names=["c", "s", "e"])
    m["c"] = m.c.str.lower(); m["s"] = pd.to_datetime(m.s); m["e"] = pd.to_datetime(m.e)
    return m[m.c.isin(CODE_IX)]


def adds_dels(ix):
    m = members(ix); adds, dels = [], []
    for e in review_days():
        de = D[e]
        a = m[(m.s >= de - pd.Timedelta(days=10)) & (m.s <= de + pd.Timedelta(days=40))]
        adds += [(e, CODE_IX[c]) for c in a.c.unique()]
        d = m[(m.e >= de - pd.Timedelta(days=40)) & (m.e <= de + pd.Timedelta(days=40)) & (m.e < pd.Timestamp("2026-11-30"))]
        for _, r in d.iterrows():
            back = m[(m.c == r.c) & (m.s > r.e) & (m.s <= r.e + pd.Timedelta(days=40))]
            if len(back) == 0: dels.append((e, CODE_IX[r.c]))
    return sorted(set(adds)), sorted(set(dels))


# ---------------------------------------------------------------- 高送转、解禁、复牌
def split_events(thr):
    rc = pd.DataFrame(P["raw_close"]).ffill().values
    rprev = np.vstack([np.full(N, np.nan), rc[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = rprev / P["ref"]
    tt, jj = np.where((ratio >= thr) & VALID)
    return list(zip(tt, jj))


def listing_dates():
    k = np.searchsorted(CAL, D[0])
    out = {}
    for j in range(N):
        a = P["age"][:, j]; i = int(np.argmax(VALID[:, j])) if VALID[:, j].any() else None
        if i is None: continue
        first = k + i - int(a[i])
        if 0 <= first < len(CAL): out[j] = CAL[first]
    return out


def lockups(days):
    out = []
    for j, ld in listing_dates().items():
        if ld < pd.Timestamp("2006-06-01"): continue
        l = first_after(ld + pd.Timedelta(days=days))
        if l is not None and l <= LASTV[j]: out.append((l, j))
    return out


def resumptions(min_gap):
    out = []
    for j in range(N):
        v = VALID[:, j]; idx = np.where(v)[0]
        if len(idx) < 2: continue
        gaps = np.diff(idx)
        for k in np.where(gaps - 1 >= min_gap)[0]:
            s, r = idx[k], idx[k + 1]
            if P["age"][s, j] >= 60: out.append((r, j))
    return out


# ---------------------------------------------------------------- 指数择时的仓位
def month_ends():
    s = pd.Series(np.arange(T), index=D); return s.groupby(D.to_period("M")).max().values


def tom_pos(before, after):
    pos = np.zeros(T)
    for lm in month_ends():
        lo, hi = lm - before, lm + after
        if lo >= 0: pos[lo:min(hi, T)] = 1.0      # 第 lo 天收盘买，第 hi 天收盘卖
    return pos


def qend_pos(n):
    pos = np.ones(T)
    for lm in month_ends():
        if D[lm].month in (3, 6, 9, 12) and lm - n >= 0: pos[lm - n:lm] = 0.0
    return pos


def review_pos(n):
    pos = np.ones(T)
    for e in review_days():
        f = e - 1
        if f - n >= 0: pos[f - n:f] = 0.0
    return pos


def main():
    count = len(sys.argv) > 1 and sys.argv[1] == "count"
    ad = {ix: adds_dels(ix) for ix in ["csi300", "csi500", "csi1000"]}
    sp13, sp15 = split_events(1.3), split_events(1.5)
    l1, l3 = lockups(365), lockups(1095)
    rs20, rs60 = resumptions(20), resumptions(60)
    if count:
        print("调样生效日", len(review_days()), [str(D[e].date()) for e in review_days()][-6:])
        for ix, (a, d) in ad.items(): print(ix, "调入", len(a), "调出", len(d))
        print("送转≥1.3", len(sp13), "≥1.5", len(sp15), "解禁1年", len(l1), "3年", len(l3), "复牌20", len(rs20), "60", len(rs60))
        return
    R = {}

    def F(e): return e - 1

    def run(key, mk, variants, kind="event"):
        st = ev_stats(mk(1.0)); st["t_cost2"] = ev_stats(mk(2.0))["t"]; z = ev_stats(mk(0.0)); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {k: {kk: ev_stats(f())[kk] for kk in ("mean", "t", "n")} for k, f in variants.items()}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], False); st["kind"] = kind; R[key] = st
        print(key, st["verdict"], "超额 %+.3f%% t %.2f n %d" % (100 * st["mean"], st["t"], st["n"]), flush=True)

    for key, ix in [("B01", "csi300"), ("B02", "csi500"), ("B03", "csi1000")]:
        a = ad[ix][0]
        run(key, lambda c, a=a: trades_cc([(F(e) - 8, j, F(e)) for e, j in a], c),
            {"F 之前第 5 天买": lambda a=a: trades_cc([(F(e) - 5, j, F(e)) for e, j in a]),
             "F 之后第 5 天卖": lambda a=a: trades_cc([(F(e) - 8, j, F(e) + 5) for e, j in a])})
    dall = sorted(set(ad["csi300"][1] + ad["csi500"][1] + ad["csi1000"][1]))
    run("B04", lambda c: trades_cc([(F(e), j, F(e) + 20) for e, j in dall], c),
        {"只看沪深300": lambda: trades_cc([(F(e), j, F(e) + 20) for e, j in ad["csi300"][1]]),
         "只看中证500": lambda: trades_cc([(F(e), j, F(e) + 20) for e, j in ad["csi500"][1]]),
         "持有 10 天": lambda: trades_cc([(F(e), j, F(e) + 10) for e, j in dall])})
    run("B05", lambda c: trades_cc([(x - 3, j, x - 1) for x, j in sp13], c),
        {"比例 ≥ 1.5": lambda: trades_cc([(x - 3, j, x - 1) for x, j in sp15]),
         "之前第 5 天买": lambda: trades_cc([(x - 5, j, x - 1) for x, j in sp13])})
    run("B06", lambda c: trades_cc([(x, j, x + 20) for x, j in sp13], c),
        {"比例 ≥ 1.5": lambda: trades_cc([(x, j, x + 20) for x, j in sp15]),
         "持有 60 天": lambda: trades_cc([(x, j, x + 60) for x, j in sp13])})
    for key, L in [("B07", l1), ("B08", l3)]:
        run(key, lambda c, L=L: trades_cc([(l + 5, j, l + 25) for l, j in L], c),
            {"L 当天买": lambda L=L: trades_cc([(l, j, l + 20) for l, j in L]),
             "持有 60 天": lambda L=L: trades_cc([(l + 5, j, l + 65) for l, j in L])})
    run("B09", lambda c: trades_cc([(r, j, r + 10) for r, j in rs20], c),
        {"停牌至少 60 天": lambda: trades_cc([(r, j, r + 10) for r, j in rs60]),
         "R 之后第 5 天买": lambda: trades_cc([(r + 5, j, r + 15) for r, j in rs20])})

    def ix(key, pos, code, variants):
        st = idx_stats(pos, code); st["t_cost2"] = idx_stats(pos, code, side=2 * ETF_SIDE, shift=False)["t"]
        z = idx_stats(pos, code, side=0.0, shift=False); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {k: {kk: idx_stats(*f(), shift=False)[kk] for kk in ("mean", "t")} for k, f in variants.items()}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], True); st["kind"] = "index"; R[key] = st
        print(key, st["verdict"], "择时超额 %+.2f%%/年 t %.2f p %s" % (100 * st["mean"], st["t"], st.get("shift_p")), flush=True)

    hs, zz = "sh000300", "sh000852"
    ix("B10", tom_pos(1, 3), hs, {"最后 2 天 + 前 2 天": lambda: (tom_pos(2, 2), hs), "中证1000": lambda: (tom_pos(1, 3), zz),
                                  "晚一天": lambda: (tom_pos(1, 3), hs, 1)})
    ix("B11", qend_pos(5), hs, {"最后 3 天": lambda: (qend_pos(3), hs), "最后 10 天": lambda: (qend_pos(10), hs),
                                "中证1000": lambda: (qend_pos(5), zz)})
    ix("B12", review_pos(5), hs, {"3 天": lambda: (review_pos(3), hs), "10 天": lambda: (review_pos(10), hs),
                                  "中证1000": lambda: (review_pos(5), zz)})
    os.makedirs(os.path.join(H, "results"), exist_ok=True)
    json.dump(R, open(os.path.join(H, "results", "results2.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
