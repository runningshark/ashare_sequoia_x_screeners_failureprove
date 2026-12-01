# -*- coding: utf-8 -*-
"""A股第八轮：Sequoia-X 的 6 个选股策略。py r8.py（写 results/results8.json）。规则见《事先登记_A股第八轮.md》。
条件照抄 sngyai/Sequoia-X（提交 444c0db）的 sequoia_x/strategy/*.py；买卖用第一轮的开盘引擎（engine1.trades_fixed）。"""
import json, os
import numpy as np
import pandas as pd
import engine1 as E1
from engine1 import P, D, T, N, VALID, T0, ev_stats, trades_fixed, lag
from common import H, _read

E1.THR = 3.1
CAL = pd.DatetimeIndex(P["cal_all"]); IX = np.searchsorted(CAL, D)


def volume():
    f = os.path.join(H, "data", "volume_r8.npy")
    if os.path.exists(f): return np.load(f)
    v = np.full((T, N), np.nan, dtype=np.float32)
    for j, c in enumerate(P["codes"]): v[:, j] = _read(c, "volume", CAL)[IX]
    np.save(f, v); return v


def _b(x):
    with np.errstate(invalid="ignore"):
        return np.nan_to_num(np.asarray(x, dtype=float)).astype(bool) & VALID


def signals():
    """逐条算，算完马上转成布尔矩阵，省内存。"""
    f32 = lambda k: np.where(VALID, P[k], np.nan).astype(np.float32)
    C = f32("close"); pc = lag(C, 1); S = {}
    Hh = f32("high")
    h20 = pd.DataFrame(Hh).shift(1).rolling(20).max().values.astype(np.float32)
    S["H01"] = _b((C > h20) & (f32("amount") > 100000) & (C > f32("open")) & (C > pc)); del h20
    V = np.where(VALID, volume(), np.nan).astype(np.float32)
    Cf = pd.DataFrame(C); Vf = pd.DataFrame(V)
    m5 = Cf.rolling(5).mean().values.astype(np.float32); m20 = Cf.rolling(20).mean().values.astype(np.float32)
    v20 = Vf.rolling(20).mean().values.astype(np.float32)
    S["H02"] = _b((lag(m5, 1) < lag(m20, 1)) & (m5 > m20) & (V > 1.5 * v20)); del m5
    L = f32("low"); Hf, Lf = pd.DataFrame(Hh), pd.DataFrame(L)
    h40 = Hf.rolling(40).max().values.astype(np.float32); l40 = Lf.rolling(40).min().values.astype(np.float32)
    h10 = Hf.rolling(10).max().values.astype(np.float32); l10 = Lf.rolling(10).min().values.astype(np.float32)
    vprev20 = Vf.shift(1).rolling(20).mean().values.astype(np.float32)
    S["H03"] = _b((h40 / l40 > 1.6) & (h10 / l10 < 1.15) & (l10 >= h40 * 0.8) & (V < 0.6 * vprev20)); del h40, l40, h10, l10, vprev20
    S["H04"] = _b((pc >= lag(C, 2) * 1.095) & (C < f32("open")) & (V > 2 * lag(V, 1)) & (L >= pc))
    m60 = Cf.rolling(60).mean().values.astype(np.float32)
    S["H05"] = _b((lag(m20, 1) > lag(m60, 1)) & (C <= pc * 0.905) & (V > 2 * v20)); del m60, m20, v20, V, Vf
    r120 = (Cf / Cf.shift(120) - 1).where(pd.DataFrame(P["univ"])).rank(axis=1, pct=True).values.astype(np.float32)
    hh120 = Hf.rolling(120, min_periods=60).max().values.astype(np.float32)
    S["H06"] = _b((r120 >= 0.90) & (C >= hh120 * 0.90))
    return S


NAMES = {"H01": "海龟突破", "H02": "均线放量", "H03": "高窄旗形", "H04": "涨停洗盘", "H05": "上升趋势跌停", "H06": "RPS 突破"}


def main():
    R = {}
    S = signals()
    for k, s in S.items():
        mk = lambda c, s=s: trades_fixed(s, 5, cost=c)
        st = ev_stats(mk(1.0)); st["t_cost2"] = ev_stats(mk(2.0))["t"]; z = ev_stats(mk(0.0)); st["mean_cost0"], st["t_cost0"] = z["mean"], z["t"]
        st["variants"] = {"持有 10 天": {kk: ev_stats(trades_fixed(s, 10))[kk] for kk in ("mean", "t", "n")},
                          "持有 20 天": {kk: ev_stats(trades_fixed(s, 20))[kk] for kk in ("mean", "t", "n")}}
        st["verdict"], st["criteria"] = E1.verdict(st, st["variants"], False); st["kind"] = "event"; R[k] = st
        print(k, NAMES[k], st["verdict"], "超额 %+.3f%% t %.2f n %d" % (100 * st["mean"], st["t"], st["n"]), flush=True)
    os.makedirs(os.path.join(H, "results"), exist_ok=True)
    json.dump(R, open(os.path.join(H, "results", "results8.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1,
              default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))


if __name__ == "__main__":
    main()
