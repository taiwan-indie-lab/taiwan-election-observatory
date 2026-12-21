"""2028 立委席次模擬（由 model.py 在總統模擬後載入）。
與總統大選同一套全國擺盪：每次模擬抽一個對決情境與全國誤差 →
  總統：藍白合看二黨得票、三腳督看相對多數
  區域 73 席：2024 各選區「綠營 vs 在野整合」二黨得票 + 全國擺盪 × β + 縣市共同誤差 + 選區誤差
  不分區 34 席：政黨票（5% 門檻、最大餘數法）
  原住民 6 席：2024 基準（藍 3＋藍營黨團無黨 1、綠 2），大幅擺盪時 ±1
產出：各黨席次分布、國會過半機率、總統×國會組合（完全執政／分立政府）、各選區綠營勝率。
"""
import json, random, statistics


def run(D, sc, matchups, national_core, T, P24, n_sims=20000, seed=2028):
    leg = json.loads((D / "legislative.json").read_text(encoding="utf-8"))
    L = sc.get("legislative", {})
    beta = L.get("district_beta", 0.9)
    sd_d, sd_c = L.get("district_sd", 3.0), L.get("county_sd", 1.5)
    three_bonus = L.get("threeway_district_bonus", 1.5)
    tpp_list_mu, tpp_list_sd = L.get("tpp_list_mean", 17.0), L.get("tpp_list_sd", 3.0)
    oth_mu = L.get("other_list_mean", 6.5)
    MAJ = leg["seats_2024"]["majority"]

    def tp(d, k, t):
        dd = d + t * T["to_dpp"]; oo = k + t * T["to_opp"]
        return dd / (dd + oo) * 100
    base_nat = tp(P24["DPP"], P24["KMT"], P24["TPP"])  # 2024 總統：藍白合口徑的綠營二黨得票

    dists = []
    for x in leg["districts"]:
        # 第三人選票：同陣營 70%、跨陣營 15%（以 2024 重現校準：區域綠 37 vs 實際 36，僅 3 區不符）；當選人本人則全計
        own, cross = L.get("other_own", 0.7), L.get("other_cross", 0.15)
        g = b = 0.0
        for o in x["others"]:
            f_own = 1.0 if o["name"] == x["winner"] else own
            if o["align"] == "G": g += o["share"] * f_own; b += o["share"] * (0 if f_own == 1 else cross)
            if o["align"] == "B": b += o["share"] * f_own; g += o["share"] * (0 if f_own == 1 else cross)
        w = sum(o["share"] for o in x["others"] if o["align"] == "W")
        dd = x["DPP"] + g + (x["TPP"] + w) * T["to_dpp"]
        oo = x["KMT"] + b + (x["TPP"] + w) * T["to_opp"]
        dists.append({"key": f'{x["county"]}-{x["no"]}', "county": x["county"], "no": x["no"], "winner2024": x["winner"], "party2024": x["party"],
                      "d2p": dd / (dd + oo) * 100})

    rng = random.Random(seed)
    weights = [m["likelihood"] for m in matchups]
    fd = T["to_dpp"] / (T["to_dpp"] + T["to_opp"])
    A = T.get("abstain", 0) * P24["TPP"] / (100 - T.get("abstain", 0) * P24["TPP"]) * 100  # 與 model.py 相同：白營自推時回流的棄投者
    counties = sorted({d["county"] for d in dists})
    seat_rec = {"DPP": [], "OPP": [], "KMT": [], "TPP": [], "IND": []}  # KMT＝國民黨黨團（含藍營無黨籍）；IND＝其中的無黨籍
    part = {k: [] for k in ("dist_DPP", "dist_OPP", "list_DPP", "list_KMT", "list_TPP", "ind_DPP", "ind_KMT", "pv_DPP", "pv_KMT", "pv_TPP", "pv_OTH")}
    dsum = {d["key"]: 0.0 for d in dists}
    dwin = {d["key"]: 0 for d in dists}
    combo = {"綠總統＋綠過半": 0, "綠總統＋在野過半": 0, "藍總統＋在野過半": 0, "藍總統＋綠過半": 0, "其他（無人過半）": 0}
    dpp_maj = opp_maj = kmt_alone = kmt_caucus = 0

    for _ in range(n_sims):
        m = rng.choices(matchups, weights)[0]
        e = rng.gauss(0, sc["national_sd"])
        dn = national_core - m["opp_effect"] + e
        three = m["type"] == "三腳督"
        if three:
            tpp_p = max(3.0, rng.gauss(m.get("tpp_share", 15), m.get("tpp_sd") or sc["tpp_sd"]))
            x = max(0.0, tpp_p * (100 + A) / 100 - A)
            dv = dn - x * fd; kv = (100 - dn) - x * (1 - fd); tv = A + x
            pres_dpp = dv > kv and dv > tv
        else:
            pres_dpp = dn > 50
        swing = dn - base_nat
        # 區域
        cn = {c: rng.gauss(0, sd_c) for c in counties}
        d_seats = ind_dist = 0
        for d in dists:
            v = d["d2p"] + beta * swing + cn[d["county"]] + rng.gauss(0, sd_d) + (three_bonus if three else 0)
            dsum[d["key"]] += v
            if v > 50:
                d_seats += 1; dwin[d["key"]] += 1
            elif d["party2024"] not in ("DPP", "KMT"):
                ind_dist += 1  # 2024 由藍營無黨籍當選、2028 仍由在野拿下的選區（如苗栗 1）
        o_seats = len(dists) - d_seats
        # 不分區
        tpp_l = max(0.0, rng.gauss(tpp_list_mu + (3 if three else 0), tpp_list_sd))
        oth_l = max(2.0, rng.gauss(oth_mu, 1.0))
        dpp_l = L.get("dpp_list_2024", 36.16) + 0.9 * swing + rng.gauss(0, 1.5)
        kmt_l = 100 - tpp_l - oth_l - dpp_l
        elig = {k: v for k, v in {"DPP": dpp_l, "KMT": kmt_l, "TPP": tpp_l}.items() if v >= 5}
        tot = sum(elig.values())
        quota = {k: v / tot * 34 for k, v in elig.items()}
        alloc = {k: int(q) for k, q in quota.items()}
        for k in sorted(quota, key=lambda k: quota[k] - alloc[k], reverse=True)[: 34 - sum(alloc.values())]:
            alloc[k] += 1
        # 原住民
        ind_d = 2 + (1 if swing > 3 and rng.random() < 0.3 else 0) - (1 if swing < -3 and rng.random() < 0.3 else 0)
        dpp = d_seats + alloc.get("DPP", 0) + ind_d
        tpp = alloc.get("TPP", 0)
        kmt = o_seats + alloc.get("KMT", 0) + (6 - ind_d)  # 含藍營黨團無黨籍
        ind = ind_dist + (1 if 6 - ind_d >= 4 else 0)  # 原住民：2024 藍營 4 席中 1 席為無黨籍（高金素梅）
        opp = kmt + tpp
        for k, v in (("dist_DPP", d_seats), ("dist_OPP", o_seats), ("list_DPP", alloc.get("DPP", 0)), ("list_KMT", alloc.get("KMT", 0)), ("list_TPP", alloc.get("TPP", 0)),
                     ("ind_DPP", ind_d), ("ind_KMT", 6 - ind_d), ("pv_DPP", dpp_l), ("pv_KMT", kmt_l), ("pv_TPP", tpp_l), ("pv_OTH", oth_l)):
            part[k].append(v)
        seat_rec["DPP"].append(dpp); seat_rec["KMT"].append(kmt); seat_rec["TPP"].append(tpp); seat_rec["OPP"].append(opp); seat_rec["IND"].append(ind)
        if dpp >= MAJ: dpp_maj += 1
        if opp >= MAJ: opp_maj += 1
        if kmt - ind >= MAJ: kmt_alone += 1
        if kmt >= MAJ: kmt_caucus += 1
        if pres_dpp and dpp >= MAJ: combo["綠總統＋綠過半"] += 1
        elif pres_dpp and opp >= MAJ: combo["綠總統＋在野過半"] += 1
        elif not pres_dpp and opp >= MAJ: combo["藍總統＋在野過半"] += 1
        elif not pres_dpp and dpp >= MAJ: combo["藍總統＋綠過半"] += 1
        else: combo["其他（無人過半）"] += 1

    N = n_sims
    def summ(a):
        s = sorted(a)
        return {"median": statistics.median(s), "mean": round(sum(s) / N, 1), "p10": s[int(N * .1)], "p90": s[int(N * .9)],
                "hist": {str(k): round(v / N * 100, 2) for k, v in sorted({x: s.count(x) for x in set(s)}.items())}}
    for d in dists:
        d["dpp_win_prob"] = round(dwin[d["key"]] / N * 100, 1)
        d["d2p"] = round(d["d2p"], 2)
        d["proj2028"] = round(dsum[d["key"]] / N, 1)
    return {
        "majority": MAJ,
        "seats": {k: summ(v) for k, v in seat_rec.items()},
        "prob": {"dpp_majority": round(dpp_maj / N * 100, 1), "opp_majority": round(opp_maj / N * 100, 1),
                 "kmt_alone_majority": round(kmt_alone / N * 100, 1),  # 國民黨籍本身過半（不含無黨籍）
                 "kmt_caucus_majority": round(kmt_caucus / N * 100, 1),  # 國民黨黨團（含藍營無黨籍）過半
                 "tpp_kingmaker": round(sum(1 for i in range(N) if seat_rec["DPP"][i] < MAJ and seat_rec["KMT"][i] < MAJ) / N * 100, 1)},
        "parts": {k: {"median": round(statistics.median(v), 1), "p10": round(sorted(v)[int(N * .1)], 1), "p90": round(sorted(v)[int(N * .9)], 1)} for k, v in part.items()},
        "combo": {k: round(v / N * 100, 1) for k, v in combo.items()},
        "districts": dists,
        "assumptions": {"district_beta": beta, "district_sd": sd_d, "county_sd": sd_c, "threeway_district_bonus": three_bonus,
                        "tpp_list_mean": tpp_list_mu, "tpp_list_sd": tpp_list_sd, "base_nat_2p_2024": round(base_nat, 2)},
    }
