"""選民結構分析（由 model.py 載入）
1. 年齡層投票傾向：推估值校正到 2024 全國實際得票
2. 世代替換：2024→2028 新選民進場、老年選民凋零，對全國得票的淨效果
3. 縣市結構迴歸：縣市傾向 ~ 高齡比例 + 客家比例 + 原住民比例 + 南部 + 金馬，
   拆出「人口結構可解釋的部分」與「政黨在地經營的超額表現（殘差）」
"""
import numpy as np


def two_party(d, k, t, T):
    dd = d + t * T["to_dpp"]
    oo = k + t * T["to_opp"]
    return dd / (dd + oo) * 100


def compute(demo, counties, P24, T):
    out = {}
    av = demo["age_vote_2024"]
    share = np.array(av["electorate_share"]) / 100
    turn = np.array(av["turnout"])
    V = np.array([av["DPP"], av["KMT"], av["TPP"]], dtype=float).T  # band × party
    votes = share * turn
    # 迭代校正（raking）：各黨全國加權得票 = 2024 實際
    target = np.array([P24["DPP"], P24["KMT"], P24["TPP"]])
    for _ in range(50):
        nat = (V * votes[:, None]).sum(0) / votes.sum()
        V *= target / nat
        V = V / V.sum(1, keepdims=True) * 100
    out["age_vote_calibrated"] = {b: dict(zip(("DPP", "KMT", "TPP"), np.round(V[i], 1).tolist())) for i, b in enumerate(av["bands"])}
    out["age_two_party_unified"] = {b: round(two_party(*V[i], T), 1) for i, b in enumerate(av["bands"])}

    # 世代替換
    co = demo["cohort_2028"]
    E = demo["national"]["electorate_2024"]
    band_votes = share * E * turn  # 各年齡層實際投票人數（2024）
    base = (V * band_votes[:, None]).sum(0)
    deaths = np.zeros(len(share))
    for b, f in co["death_age_mix"].items():
        deaths[av["bands"].index(b)] = co["deaths_4yr"] * f
    removed = (V * (deaths * turn)[:, None]).sum(0)
    nl = co["new_voter_lean"]
    newv = np.array([nl["DPP"], nl["KMT"], nl["TPP"]], dtype=float)

    def scen(n_new):
        tot = base - removed + newv * n_new * co["new_voter_turnout"]
        sh = tot / tot.sum() * 100
        return sh

    b3 = base / base.sum() * 100
    s20 = scen(co["new_voters_20plus"])
    s18 = scen(co["new_voters_20plus"] + co["new_voters_if_18"])
    tp = lambda s: two_party(*s, T)
    out["cohort"] = {
        "base_2024": np.round(b3, 2).tolist(),
        "2028_age20": np.round(s20, 2).tolist(),
        "2028_age18": np.round(s18, 2).tolist(),
        "drift_two_party_age20": round(tp(s20) - tp(b3), 2),
        "drift_two_party_age18": round(tp(s18) - tp(b3), 2),
        "drift_tpp_share_age20": round(s20[2] - b3[2], 2),
        "drift_tpp_share_age18": round(s18[2] - b3[2], 2),
    }

    # 縣市結構迴歸（以選舉人數加權）
    dc = demo["county"]
    ids = [c["id"] for c in counties if c["id"] in dc]
    y = np.array([next(c["_rel"] for c in counties if c["id"] == i) for i in ids])
    w = np.array([next(c["_electorate"] for c in counties if c["id"] == i) for i in ids])
    SOUTH = {"YUN", "CYI", "CYQ", "TNN", "KHH", "PIF"}   # 濁水溪以南：台灣最主要的南北政治分界
    KINMA = {"KIN", "LIE"}                               # 金馬：兩岸前線、歷史上屬福建省
    X = np.array([[1, dc[i]["age65"], dc[i]["hakka"], dc[i]["indigenous"], i in SOUTH, i in KINMA] for i in ids], dtype=float)
    Wm = np.sqrt(w)[:, None]
    beta, *_ = np.linalg.lstsq(X * Wm, y * Wm[:, 0], rcond=None)
    fit = X @ beta
    resid = y - fit
    ss_res = (w * resid ** 2).sum()
    ss_tot = (w * (y - np.average(y, weights=w)) ** 2).sum()
    out["regression"] = {
        "coef": {"const": round(beta[0], 2), "age65": round(beta[1], 3), "hakka": round(beta[2], 3), "indigenous": round(beta[3], 3), "south": round(beta[4], 2), "kinma": round(beta[5], 2)},
        "r2_weighted": round(1 - ss_res / ss_tot, 3),
        "n": len(ids),
    }
    out["county"] = {i: {"fitted": round(fit[k], 2), "residual": round(resid[k], 2)} for k, i in enumerate(ids)}
    return out
