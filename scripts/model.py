"""
2028 總統大選預測模型（v1）
--------------------------------
方法：四個訊號加權 → 全國「民進黨 vs 在野」二黨得票率 → 蒙地卡羅模擬到縣市層級。

訊號（皆換算為「民進黨候選人在 綠 vs 藍(+白) 中的二黨得票率」）：
  1. 結構基本盤：2024 總統三黨得票 + 民眾黨選民流向假設
  2. 對決民調：最新頭對頭民調（依時間衰減加權）
  3. 執政評價：總統滿意度 → 現任者得票（Abramowitz 式線性關係，係數保守）
  4. 地方選舉訊號：2026 縣市長全國累計得票（台灣經驗顯示預測力弱 → 低權重）

情境：
  A. 藍白合（單一在野候選人）  B. 三腳督（藍、白各自參選）
  候選人效應：依民調好感度、地方戰績給定的先驗（可在 data/scenarios.json 調整）

執行：python -I scripts/model.py   → 產出 data/forecast.json
"""
import json, math, random, statistics, datetime, pathlib
import sys
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"

def load(name):
    return json.loads((D / name).read_text(encoding="utf-8"))

counties = load("counties.json")["counties"]
polls = load("polls.json")
sc = load("scenarios.json")

base = polls["elections_baseline"]
P24 = base["2024_president"]

# ---------- 縣市權重與 2024 基準校正 ----------
w = {c["id"]: c["population_10k"] for c in counties}
W = sum(w.values())
raw = {k: sum(c["pres2024"][k] * w[c["id"]] for c in counties) / W for k in ("DPP", "KMT", "TPP")}
# 縣市數字為近似值 → 以全國官方結果校正比例，保持縣市相對差異
calib = {k: P24[k] / raw[k] for k in raw}
for c in counties:
    p = {k: c["pres2024"][k] * calib[k] for k in calib}
    s = sum(p.values())
    c["_p24"] = {k: v / s * 100 for k, v in p.items()}

T = sc["tpp_transfer"]  # 民眾黨選民在藍白合時的流向

def two_party_from_three(dpp, kmt, tpp, t=T):
    d = dpp + tpp * t["to_dpp"]
    o = kmt + tpp * t["to_opp"]
    return d / (d + o) * 100

# ---------- 訊號 1：結構基本盤 ----------
sig_fund = two_party_from_three(P24["DPP"], P24["KMT"], P24["TPP"])

# ---------- 訊號 2：對決民調（時間衰減） ----------
# 「今天」＝執行當天的台灣日期（民調依此計算新舊、自動降權）；要重現舊結果可設環境變數 AS_OF=YYYY-MM-DD
import os
today = datetime.date.fromisoformat(os.environ["AS_OF"]) if os.environ.get("AS_OF") else (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).date()
def age_months(s):
    """民調距今月數（以天數換算，平均每月 30.44 天）：11/30 與 12/1 的民調只差 1 天，不再差一整個月。"""
    d = datetime.date.fromisoformat(s[:10]) if len(s) >= 10 else datetime.date(int(s[:4]), int(s[5:7]), 15)
    return max(0, (today - d).days) / 30.44
num = den = 0.0
# 民調機構評分（data/pollster_track.json，以 2026 九合一實際結果校準）：準確度加權 + 修正系統性偏差（收縮一半）
_pt = json.loads((D / "pollster_track.json").read_text(encoding="utf-8")) if (D / "pollster_track.json").exists() else {}
_rating = {r["pollster"]: r for r in _pt.get("ratings", [])}
def pollster_rating(p):
    """以執行單位（executed_by）比對評分；沒有標註時才用名稱完全相符比對。"""
    name = p.get("executed_by") or p["pollster"]
    return _rating.get(name)
poll_detail = []
# 民進黨候選人：candidates.json 的提名人（或 prior 最高者），不寫死人名；沒有登錄檔時退回現任總統
def _dpp_name():
    cp = D / "candidates.json"
    if cp.exists():
        cs = [c for c in json.loads(cp.read_text(encoding="utf-8"))["parties"]["DPP"]["candidates"] if c["status"] != "withdrawn"]
        nom = [c for c in cs if c["status"] == "nominee"]
        if nom or cs:
            return max(nom or cs, key=lambda c: c.get("prior", 0))["name"]
    return "賴清德"
DPP_NAME = _dpp_name()
# 候選人效應（相對一般藍營候選人）：對決民調先換算回「一般在野候選人」，模擬時才依情境扣回，避免同一候選人效應算兩次
def _effects():
    cp = D / "candidates.json"
    if not cp.exists():
        return {}
    cj = json.loads(cp.read_text(encoding="utf-8"))
    eff = {c["name"]: c.get("effect", 0) for pk in ("KMT", "TPP") for c in cj["parties"].get(pk, {}).get("candidates", []) if "effect" in c}
    eff.update({c["name"]: c.get("effect", 0) for c in cj.get("coalition", {}).get("lead_candidates", [])})
    return eff
CAND_EFFECT = _effects()
for p in polls["head_to_head"]:
    r = p["results"]
    if DPP_NAME not in r:
        continue  # 沒有問到民進黨候選人的對決民調無法換算
    d = r[DPP_NAME]
    others = [v for k, v in r.items() if k != DPP_NAME]
    kmt = max(others) if others else 0
    tpp = sum(others) - kmt
    opp_name = max(((k, v) for k, v in r.items() if k != DPP_NAME), key=lambda kv: kv[1])[0] if others else None
    est = two_party_from_three(d, kmt, tpp)
    rt = pollster_rating(p)
    q = rt["weight"] if rt else 1.0
    cand_adj = CAND_EFFECT.get(opp_name, 0)  # 例：對上盧秀燕（效應 +0.3）的民調，綠營得票 +0.3 才是對上「一般藍營候選人」
    adj = est - (rt["bias_dpp"] * 0.5 if rt else 0) + cand_adj
    wt = 0.5 ** (age_months(p["field_end"]) / sc["poll_half_life_months"]) * q
    num += adj * wt; den += wt
    poll_detail.append({"pollster": p["pollster"], "executed_by": p.get("executed_by"), "raw": round(est, 2), "adjusted": round(adj, 2), "opp": opp_name, "candidate_adj": cand_adj, "age_months": round(age_months(p["field_end"]), 1), "weight": round(wt, 3), "quality_weight": q, "grade": rt["grade"] if rt else "未評分"})
sig_poll = num / den if den else sig_fund
poll_weight_scale = min(1.0, den)  # 舊民調自動降權

# ---------- 訊號 3：執政滿意度 ----------
# 近期多家平均：90 天內每個民調品牌只取最新一筆，依新舊（半衰期 1 個月）與機構評分加權；避免單一機構的雜訊直接進模型
appr = sorted(polls["approval"], key=lambda a: a["field_end"], reverse=True)
_AW = sc.get("approval_window_days", 90); _AH = sc.get("approval_half_life_months", 1.0)
# 機構偏差（v1.8）：各家滿意度口徑不同（例：TVBS 同月份比美麗島低約 7–8 點），不修正的話「哪家最新公布，數字就往哪家靠」。
# 做法：每個品牌與基準機構在 approval_pair_days 天內的調查配對，差距取平均，再做貝氏收縮（配對越多越接近原始差距）。
def _d(s):
    return datetime.date.fromisoformat(s[:10])
def approval_house_effects(rows):
    ref = sc.get("approval_house_ref")
    tau2, s2, win = sc.get("approval_house_prior_sd", 4.0) ** 2, sc.get("approval_pair_sd", 3.0) ** 2, sc.get("approval_pair_days", 31)
    refs = [r for r in rows if r["pollster"] == ref]
    out = {ref: {"offset": 0.0, "raw_gap": 0.0, "pairs": [], "reference": True}} if ref else {}
    if not refs:
        return out
    for brand in sorted({r["pollster"] for r in rows} - {ref}):
        pairs = []
        for r in (x for x in rows if x["pollster"] == brand):
            near = min(refs, key=lambda x: abs((_d(x["field_end"]) - _d(r["field_end"])).days))
            gap_days = abs((_d(near["field_end"]) - _d(r["field_end"])).days)
            if gap_days <= win:
                pairs.append({"field_end": r["field_end"], "value": r["value"], "ref_field_end": near["field_end"], "ref_value": near["value"],
                              "gap": round(near["value"] - r["value"], 2)})
        if pairs:
            raw = sum(p["gap"] for p in pairs) / len(pairs)
            k = tau2 / (tau2 + s2 / len(pairs))  # 收縮係數
            out[brand] = {"offset": round(raw * k, 2), "raw_gap": round(raw, 2), "shrink": round(k, 3), "pairs": pairs}
    return out
HOUSE = approval_house_effects(polls["approval"])
_MT = {"governance": "施政滿意度", "personal": "個人滿意度／聲望"}
# 視窗內少於 2 家時逐月放寬（最多 365 天），避免又變成單一機構決定；舊民調本來就會依半衰期降權
def _brands_within(days):
    return {a["pollster"] for a in appr if age_months(a["field_end"]) * 30.44 <= days}
_win = _AW
while len(_brands_within(_win)) < 2 and _win < 365:
    _win += 30
_seen, appr_used = set(), []
for a in appr:
    if a["pollster"] in _seen or age_months(a["field_end"]) * 30.44 > _win:
        continue
    _seen.add(a["pollster"])
    rt = pollster_rating(a)
    off = (HOUSE.get(a["pollster"]) or {}).get("offset", 0.0)
    appr_used.append({"pollster": a["pollster"], "field_end": a["field_end"], "value": a["value"], "metric_type": _MT.get(a.get("metric_type"), a.get("metric_type")),
                      "house_offset": off, "adjusted": round(a["value"] + off, 2),
                      "weight": round(0.5 ** (age_months(a["field_end"]) / _AH) * (rt["weight"] if rt else 1.0), 3)})
if not appr_used:  # 視窗內沒有民調時退回最新一筆
    off = (HOUSE.get(appr[0]["pollster"]) or {}).get("offset", 0.0)
    appr_used = [{"pollster": appr[0]["pollster"], "field_end": appr[0]["field_end"], "value": appr[0]["value"], "metric_type": _MT.get(appr[0].get("metric_type"), appr[0].get("metric_type")),
                  "house_offset": off, "adjusted": round(appr[0]["value"] + off, 2), "weight": 1.0}]
latest_appr = sum(a["adjusted"] * a["weight"] for a in appr_used) / sum(a["weight"] for a in appr_used)
latest_appr_unadjusted = sum(a["value"] * a["weight"] for a in appr_used) / sum(a["weight"] for a in appr_used)
sig_appr = 50 + sc["approval_slope"] * (latest_appr - 50)

# ---------- 訊號 4：2026 地方選舉 ----------
L = load("counties.json")["mayor_aggregate_2026"]  # 唯一來源（polls.json 的 elections_baseline 同名欄位只是舊副本）
_cv = load("counties.json")["councils2026"]["vote_share_national"]
sig_local_mayor = L["DPP"] / (L["DPP"] + L["KMT"]) * 100
sig_local_council = _cv["DPP"] / (_cv["DPP"] + _cv["KMT"]) * 100
sig_local = (sig_local_mayor + sig_local_council) / 2  # 縣市長（候選人效應大）與議員（政黨對決）各半

# ---------- 訊號 5：學術（政大選研中心政黨認同，以歷屆總統大選回測校正） ----------
ACAD = load("academic.json")["nccu"]
def _pid2p(d, k, t):
    return (d + t * T["to_dpp"]) / (d + t * T["to_dpp"] + k + t * T["to_opp"]) * 100
_bt = ACAD["backtest"]["rows"]
for r in _bt:
    r["pid_2p"] = round(_pid2p(r["DPP"], r["KMT"], r["TPP"]), 2)
    r["resid"] = round(r["actual_2p"] - r["pid_2p"], 2)
# 近期權重較高（半衰期 2 屆＝8 年）：2024 起有民眾黨，選民結構與過去不同
_last = max(r["election"] for r in _bt)
_w = [0.5 ** ((_last - r["election"]) / 8) for r in _bt]
acad_offset = sum(w * r["resid"] for w, r in zip(_w, _bt)) / sum(_w)
acad_offset_equal = statistics.mean(r["resid"] for r in _bt)
acad_sd = statistics.stdev(r["resid"] for r in _bt)
_pp = ACAD["party"]
acad_raw = _pid2p(_pp["DPP"][-1], _pp["KMT"][-1], _pp["TPP"][-1] or 0)
sig_acad = acad_raw + acad_offset
acad_range = {"equal_weight": round(acad_raw + acad_offset_equal, 2), "recency": round(sig_acad, 2), "only_2024": round(acad_raw + _bt[-1]["resid"], 2)}

wts = dict(sc["signal_weights"])
wts["poll"] *= poll_weight_scale
S = sum(wts.values())
national_core = (wts["fund"] * sig_fund + wts["poll"] * sig_poll + wts["appr"] * sig_appr + wts["local"] * sig_local + wts.get("acad", 0) * sig_acad) / S

signals = {
    "fund": round(sig_fund, 2), "poll": round(sig_poll, 2),
    "appr": round(sig_appr, 2), "local": round(sig_local, 2), "acad": round(sig_acad, 2),
    "acad_detail": {"raw": round(acad_raw, 2), "offset": round(acad_offset, 2), "sd": round(acad_sd, 2), "range": acad_range, "as_of": ACAD["years"][-1], "backtest": _bt},
    "weights": {k: round(v / S, 3) for k, v in wts.items()},
    "core_dpp_two_party": round(national_core, 2),
    "local_mayor": round(sig_local_mayor, 2), "local_council": round(sig_local_council, 2),
    "poll_detail": poll_detail,
    "approval_avg": round(latest_appr, 2), "approval_detail": appr_used,
    "approval_avg_unadjusted": round(latest_appr_unadjusted, 2), "approval_window_days": _win,
    "approval_house": {"reference": sc.get("approval_house_ref"), "effects": HOUSE},
}

# ---------- 縣市基準（藍白合下的二黨得票） ----------
nat24_tp = sig_fund
for c in counties:
    p = c["_p24"]
    c["_tp24"] = two_party_from_three(p["DPP"], p["KMT"], p["TPP"])
    c["_pvi24"] = c["_tp24"] - nat24_tp  # 2024 總統：相對全國的偏移（PVI）

# ---------- v1.1 縣市結構指數：得票率 × 勝負差距 × 議會席次 × 投票率 ----------
CW = sc["county_blend"]
nat_mayor_tp = L["DPP"] / (L["DPP"] + L["KMT"]) * 100
_cj = load("counties.json")
_cvn = _cj["councils2026"]["vote_share_national"]
nat_council = _cvn["DPP"] / (_cvn["DPP"] + _cvn["KMT"]) * 100
_g = _cj["grassroots2026"]
_gd = _g["township_mayor"]["DPP"] + _g["township_rep"]["DPP"] + _g["village_chief"]["DPP"]
_gk = _g["township_mayor"]["KMT"] + _g["township_rep"]["KMT"] + _g["village_chief"]["KMT"]
nat_grass = _gd / (_gd + _gk) * 100
OPP = {"KMT", "TPP", "IND"}
for c in counties:
    m, cc = c["mayor2026"], c["council2026"]
    comp = {"pvi24": c["_pvi24"]}
    # 縣市長：綠營 vs 主要在野（藍／白／藍系無黨）的二黨得票，相對全國；候選人效應大 → 收縮
    if (m["party"] == "DPP" and m["opp_party"] in OPP) or (m["opp_party"] == "DPP" and m["party"] in OPP):
        d = m["share"] if m["party"] == "DPP" else m["opp_share"]
        o = m["opp_share"] if m["party"] == "DPP" else m["share"]
        comp["mayor26"] = (d / (d + o) * 100 - nat_mayor_tp) * CW["mayor_shrink"]
    # 議員：綠得票 /（綠+藍得票），相對全國（中選會政黨得票）；議員是全面政黨對決，候選人效應小於縣市長
    cv = (c.get("council_vote2026") or {}).get("share", {})
    dv, kv = cv.get("DPP") or 0, cv.get("KMT") or 0
    if dv + kv >= 25:
        comp["council26"] = (dv / (dv + kv) * 100 - nat_council) * CW["council_shrink"]
    # 基層：鄉鎮市長 + 代表 + 村里長的綠藍掛牌席次比（多數為無黨籍，雜訊大 → 強收縮）
    gd = gk = 0
    for key in ("township2026", "township_rep2026", "village2026"):
        g = c.get(key) or {}
        gd += g.get("DPP") or 0; gk += g.get("KMT") or 0
    if gd + gk >= 8:
        comp["grassroots26"] = (gd / (gd + gk) * 100 - nat_grass) * CW["grass_shrink"]
    w = {k2: CW["weights"][k2] for k2 in comp}
    c["_rel"] = sum(comp[k2] * w[k2] for k2 in comp) / sum(w.values())
    c["_components"] = {k2: round(v, 2) for k2, v in comp.items()}
    # 投票率：以 2026 投票率相對全國平均作為動員指數，調整選舉人權重
    c["_electorate"] = c["population_10k"] * 0.83 * (m["turnout"] / 100)
# 重新置中：選舉人加權後的縣市偏移總和 = 0（由下而上與全國估計一致）
E = sum(c["_electorate"] for c in counties)
shift = sum(c["_rel"] * c["_electorate"] for c in counties) / E
for c in counties:
    c["_rel"] -= shift

# ---------- 選民結構：世代替換修正基本盤 + 縣市結構迴歸 ----------
import importlib.util
_spec = importlib.util.spec_from_file_location("demography", pathlib.Path(__file__).with_name("demography.py"))
demography = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(demography)
demo_out = None
if (D / "demographics.json").exists():
    demo_out = demography.compute(load("demographics.json"), counties, P24, T)
    drift = demo_out["cohort"]["drift_two_party_age18" if sc.get("voting_age_18_in_2028") else "drift_two_party_age20"]
    sig_fund += drift
    national_core += drift * wts["fund"] / S
    signals["fund"] = round(sig_fund, 2)
    signals["core_dpp_two_party"] = round(national_core, 2)
    signals["cohort_drift"] = drift

# ---------- 三腳督換算 ----------
# 藍白合口徑的二黨得票（dn）不含「白營選民中原本會棄投」的部分（tpp_transfer.abstain）。白營自推人選時，這群人會回來投白營，
# 所以白營得票 = 回流的棄投者 A + 從綠、藍兩邊依流向比例拉走的 x；三人得票再以三腳督的總票數換算成百分比。
ABSTAIN_POOL = T["abstain"] * P24["TPP"] / (100 - T["abstain"] * P24["TPP"]) * 100  # 以藍白合口徑（綠+藍=100）計的棄投者規模
FD = T["to_dpp"] / (T["to_dpp"] + T["to_opp"])
def three_way_split(dn, tpp_share, A=ABSTAIN_POOL):
    """dn：藍白合口徑綠營二黨得票；tpp_share：白營候選人得票率（三人合計 100）。回傳綠、藍、白得票率（合計 100）。"""
    x = max(0.0, tpp_share * (100 + A) / 100 - A)      # 白營得票中，從綠、藍兩邊拉走的部分
    d = dn - x * FD
    k = (100 - dn) - x * (1 - FD)
    t = A + x
    tot = d + k + t
    return d / tot * 100, k / tot * 100, t / tot * 100

MODEL_VERSION = "v1.8"

# ---------- 蒙地卡羅 ----------
random.seed(sc["seed"])
N = sc["simulations"]
SD_NAT = sc["national_sd"]
SD_CTY = sc["county_sd"]

def simulate(opp_effect, three_way=None, tpp_sd=None):
    """opp_effect：在野候選人效應（正值 = 有利在野，單位百分點）。
    three_way：若為三腳督，給定白營候選人全國得票率。"""
    wins = 0
    nat = []
    cty_win = {c["id"]: 0 for c in counties}
    for _ in range(N):
        e = random.gauss(0, SD_NAT)
        if three_way is None:
            dn = national_core - opp_effect + e
            nat.append(dn)
            if dn > 50: wins += 1
            for c in counties:
                v = dn + c["_rel"] + random.gauss(0, SD_CTY)
                if v > 50: cty_win[c["id"]] += 1
        else:
            # 三腳督：白營候選人從綠、藍兩邊依「流向比例」各拿走選票，採相對多數決
            tpp = max(3.0, random.gauss(three_way, tpp_sd or sc["tpp_sd"]))
            def split(dn):
                d, k, t = three_way_split(dn, tpp)
                return d, k
            dn_tp = national_core - opp_effect + e
            d, k, tv = three_way_split(dn_tp, tpp)
            nat.append(d / (d + k) * 100)  # 綠在「綠+藍」中的占比（相對多數比較用）
            if d > k and d > tv: wins += 1
            for c in counties:
                cd, ck = split(dn_tp + c["_rel"] + random.gauss(0, SD_CTY))
                if cd > ck: cty_win[c["id"]] += 1
    nat.sort()
    return {
        "dpp_win_prob": round(wins / N * 100, 1),
        "dpp_two_party_median": round(statistics.median(nat), 2),
        "dpp_two_party_p10": round(nat[int(N * 0.1)], 2),
        "dpp_two_party_p90": round(nat[int(N * 0.9)], 2),
        "county_dpp_prob": {k: round(v / N * 100, 1) for k, v in cty_win.items()},
    }

# ---------- 對決情境：由候選人登錄檔自動產生 ----------
def build_matchups():
    """依 data/candidates.json 產生對決情境與發生機率。
    - 某黨有 nominee → 只用 nominee；否則依 prior 正規化（排除 withdrawn）
    - 藍白合機率 = coalition.unified_prob（status 為「合作確定」時 =1、「破局」時 =0）"""
    p = D / "candidates.json"
    if not p.exists():
        return None
    cj = json.loads(p.read_text(encoding="utf-8"))
    def pool(party):
        allc = [c for c in cj["parties"][party]["candidates"] if c["status"] != "withdrawn"]
        cs = [c for c in allc if c["status"] != "placeholder" or c.get("prior", 0) > 0]
        if not cs:  # 該黨具名人選都退出了 → 由備用人選（例：民眾黨人選未定）代表，三腳督情境才不會整個消失
            cs = [dict(c, prior=c.get("prior") or 1.0) for c in allc if c["status"] == "placeholder"]
        nom = [c for c in cs if c["status"] == "nominee"]
        cs = nom or cs
        tot = sum(c.get("prior", 0) for c in cs) or 1
        return [(c, (c.get("prior", 0) / tot) if not nom else 1 / len(nom)) for c in cs]
    dpp = max(pool("DPP"), key=lambda x: x[1])[0]
    kmt, tpp = pool("KMT"), pool("TPP")
    co = cj["coalition"]
    up = {"合作確定": 1.0, "破局": 0.0}.get(co.get("status"), co.get("unified_prob", 0.65))
    tpp_lead = max(tpp, key=lambda x: x[1])[0] if tpp else None
    leads = list(kmt)
    for lc in co.get("lead_candidates", []):  # 白營人選也可能領銜藍白合
        leads.append(({"name": lc["name"], "effect": lc.get("effect", 0)}, lc.get("weight", 0)))
    ltot = sum(w for _, w in leads) or 1
    out = []
    for c, w in leads:
        lk = w / ltot * up
        if lk > 0.001:
            out.append({"id": f"u_{c['name']}", "type": "藍白合", "label": f"{dpp['name']} vs {c['name']}（藍白合）", "dpp": dpp["name"],
                        "opp": c["name"], "opp_effect": c.get("effect", 0), "likelihood": round(lk, 4), "note": c.get("note", "")})
    if tpp_lead and up < 1:
        for c, w in kmt:
            lk = w * (1 - up)
            if lk > 0.001:
                out.append({"id": f"t_{c['name']}", "type": "三腳督", "label": f"{dpp['name']} vs {c['name']} vs {tpp_lead['name']}", "dpp": dpp["name"],
                            "opp": c["name"], "opp_effect": c.get("effect", 0), "tpp_share": tpp_lead.get("vote_share", 15), "tpp_sd": tpp_lead.get("vote_share_sd"),
                            "tpp_candidate": tpp_lead["name"], "likelihood": round(lk, 4), "note": "藍白合破局"})
    out.sort(key=lambda m: (m["type"] != "藍白合", -m["likelihood"]))
    return out

MATCHUPS = build_matchups() or sc["matchups"]

results = []
for m in MATCHUPS:
    r = simulate(m["opp_effect"], m.get("tpp_share"), m.get("tpp_sd"))
    r.update({"id": m["id"], "label": m["label"], "dpp": m["dpp"], "opp": m["opp"], "type": m["type"], "note": m.get("note", ""),
              "likelihood": m["likelihood"], "tpp_candidate": m.get("tpp_candidate"), "opp_effect": m["opp_effect"]})
    results.append(r)

# 綜合：依各情境發生機率加權
blend = sum(r["dpp_win_prob"] * m["likelihood"] for r, m in zip(results, MATCHUPS)) / sum(m["likelihood"] for m in MATCHUPS)

out = {
    "generated": datetime.datetime.now().isoformat(timespec="seconds"),
    "as_of": today.isoformat(),
    "model_version": MODEL_VERSION,
    "signals": signals,
    "overall_dpp_win_prob": round(blend, 1),
    "matchups": results,
    "county_pvi": {c["id"]: round(c["_rel"], 2) for c in counties},
    "county_detail": {c["id"]: {
        "components": c["_components"], "lean": round(c["_rel"], 2),
        "electorate_10k": round(c["_electorate"], 1),
        "margin2026": round(c["mayor2026"]["share"] - c["mayor2026"]["opp_share"], 2),
        "median_dpp_by_matchup": {r["id"]: round((national_core - m["opp_effect"]) + c["_rel"], 1) for r, m in zip(results, MATCHUPS) if r["type"] == "藍白合"},
        # 戰場指數：勝負越接近 50%、選舉人越多 → 越關鍵
        "battleground": round((1 - abs(results[0]["county_dpp_prob"][c["id"]] - 50) / 50) * c["_electorate"], 1),
    } for c in counties},
    "county_blend": sc["county_blend"],
    "demography": demo_out,
    "assumptions": {
        "tpp_transfer": T, "national_sd": SD_NAT, "county_sd": SD_CTY,
        "approval_slope": sc["approval_slope"], "simulations": N, "threeway_abstain_pool": round(ABSTAIN_POOL, 2),
    },
}
# ---------- 立委席次（與總統同一套擺盪的聯合模擬） ----------
if (D / "legislative.json").exists():
    _ls = importlib.util.spec_from_file_location("legislative", pathlib.Path(__file__).with_name("legislative.py"))
    legislative = importlib.util.module_from_spec(_ls); _ls.loader.exec_module(legislative)
    out["legislative"] = legislative.run(D, sc, MATCHUPS, national_core, T, P24, n_sims=sc["simulations"], seed=sc["seed"])

# ---------- 快速勝率函數（共同亂數，只算全國層級）：供「今天為什麼變」拆解使用 ----------
_frng = random.Random(sc["seed"] + 1)
_FN = 20000
_FE = [_frng.gauss(0, SD_NAT) for _ in range(_FN)]
_FZ = [_frng.gauss(0, 1) for _ in range(_FN)]
def fast_blend(core):
    tot = lik = 0.0
    for m in MATCHUPS:
        w = 0
        if m.get("tpp_share") is None:
            cut = 50 - core + m["opp_effect"]
            w = sum(1 for e in _FE if e > cut)
        else:
            sd = m.get("tpp_sd") or sc["tpp_sd"]
            for e, z in zip(_FE, _FZ):
                d, k, t = three_way_split(core - m["opp_effect"] + e, max(3.0, m["tpp_share"] + sd * z))
                if d > k and d > t: w += 1
        tot += w / _FN * 100 * m["likelihood"]; lik += m["likelihood"]
    return tot / lik

# ---------- 今天為什麼變：與前一天（data/forecast_history.json）比較，拆出各訊號的貢獻 ----------
def change_breakdown():
    hp = D / "forecast_history.json"
    if not hp.exists():
        return None
    prev = [e for e in json.loads(hp.read_text(encoding="utf-8")).get("entries", []) if e["date"] < today.isoformat() and e.get("signals") and e.get("weights")]
    if not prev:
        return None
    pv = prev[-1]
    keys = [k for k in ("fund", "poll", "appr", "local", "acad") if k in pv["signals"]]
    wn = signals["weights"]
    base = fast_blend(pv["core"])
    parts = []
    for k in keys:
        # 以前一天的核心值為基準（權重和為 1，加總不變）：權重變動時，只有訊號偏離核心值的部分才算貢獻，不會出現「數值沒變卻 −27 點」
        dc = wn.get(k, 0) * (signals[k] - pv["core"]) - pv["weights"].get(k, 0) * (pv["signals"][k] - pv["core"])
        dp = fast_blend(pv["core"] + dc) - base
        parts.append({"key": k, "signal_prev": pv["signals"][k], "signal_now": signals[k], "delta_core": round(dc, 3), "delta_p": round(dp, 2)})
    delta = round(blend, 1) - pv["p_dpp"]
    return {"vs": pv["date"], "prev": pv["p_dpp"], "now": round(blend, 1), "delta": round(delta, 1),
            "core_prev": pv["core"], "core_now": round(national_core, 2), "parts": parts,
            "other": round(delta - sum(p["delta_p"] for p in parts), 2),
            "version_changed": [pv.get("model_version"), MODEL_VERSION] if pv.get("model_version") and pv.get("model_version") != MODEL_VERSION else None,
            "_note": "近似拆解：每個訊號單獨從前一天的值換成今天的值（含權重變化），其他不變，看勝率差多少；「其他」是候選人／情境機率變動、交互作用與四捨五入。"}
out["change"] = change_breakdown()

# ---------- 敏感度：三腳督改由「民眾黨人選（未定）」代表（備用人選尚未啟用時才算） ----------
_ph = next((c for c in json.loads((D / "candidates.json").read_text(encoding="utf-8"))["parties"].get("TPP", {}).get("candidates", [])
            if c["status"] == "placeholder"), None) if (D / "candidates.json").exists() else None
if _ph and not _ph.get("prior") and any(m["type"] == "三腳督" and m.get("tpp_candidate") != _ph["name"] for m in MATCHUPS):
    _rows, _tot = [], 0.0
    for r, m in zip(results, MATCHUPS):
        p = r["dpp_win_prob"]
        if m["type"] == "三腳督":
            p = simulate(m["opp_effect"], _ph.get("vote_share", 15), _ph.get("vote_share_sd"))["dpp_win_prob"]
            _rows.append({"opp": m["opp"], "with_current": r["dpp_win_prob"], "with_placeholder": p})
        _tot += p * m["likelihood"]
    out["tpp_placeholder_check"] = {"name": _ph["name"], "vote_share": _ph.get("vote_share", 15), "vote_share_sd": _ph.get("vote_share_sd"),
                                    "overall": round(_tot / sum(m["likelihood"] for m in MATCHUPS), 1), "three_way": _rows}

# ---------- 2027-03-13 立委補選：各出缺選區的簡易勝率 ----------
def byelection_forecast():
    pj = D / "policies.json"
    if not pj.exists() or not (D / "legislative.json").exists():
        return None
    B = json.loads(pj.read_text(encoding="utf-8")).get("byelection2027")
    cfg = sc.get("byelection") or {}
    if not B:
        return None
    name2id = {c["name"]: c["id"] for c in counties}
    leg = {f'{d["county"]}-{d["no"]}': d for d in load("legislative.json")["districts"]}
    may = load("legis_2026mayor.json")["districts"] if (D / "legis_2026mayor.json").exists() else {}
    w24, w26, sd, inc = cfg.get("w_legis2024", 0.5), cfg.get("w_mayor2026", 0.5), cfg.get("sd", 5.0), cfg.get("incumbency", 2.0)
    rows = []
    for s in B.get("seats", []):
        k = f'{name2id.get(s["county"].replace("臺", "台"))}-{s["no"]}'
        d, m = leg.get(k), may.get(k)
        row = {"key": k, "county": s["county"], "no": s["no"], "outgoing_party": s.get("outgoing_party")}
        comp = {}
        if d and d.get("DPP"):
            opp = d["KMT"] + d["TPP"] + sum(o["share"] for o in d.get("others", []) if o.get("align") in ("B", "W"))
            tp = d["DPP"] / (d["DPP"] + opp) * 100
            # 2024 是現任者連任，補選是開放席次 → 扣除現任優勢
            row["legis2024_2p"] = round(tp, 2)
            comp["legis2024"] = tp - (inc if d["party"] == "DPP" else -inc if d["party"] in ("KMT", "TPP") else 0)
        if m and m.get("DPP"):
            o = m["KMT"] or m["OTH"]
            if o:
                comp["mayor2026"] = m["DPP"] / (m["DPP"] + o) * 100
                row["mayor2026_2p"] = round(comp["mayor2026"], 2)
        if comp:
            ws = {"legis2024": w24, "mayor2026": w26}
            est = sum(comp[x] * ws[x] for x in comp) / sum(ws[x] for x in comp)
            row.update({"dpp_two_party": round(est, 1), "dpp_win_prob": round((1 - statistics.NormalDist(est, sd).cdf(50)) * 100, 1)})
        else:
            row["note"] = "2024 立委與 2026 縣市長民進黨都未提名，無法以綠營二黨得票估計"
        rows.append(row)
    return {"election_day": "2027-03-13", "seats": rows, "assumptions": {"w_legis2024": w24, "w_mayor2026": w26, "sd": sd, "incumbency": inc},
            "_note": "綠營二黨得票＝2024 立委（扣除現任優勢）與 2026 縣市長在該選區得票的加權平均；補選投票率低、候選人未定，標準差取 sd 點。尚未納入候選人個人因素，正式提名後仍以此為基準。"}
out["byelection2027"] = byelection_forecast()

(D / "forecast.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("signals", "overall_dpp_win_prob")}, ensure_ascii=False, indent=2))
for r in results:
    print(f'{r["label"]:<28} 綠勝率 {r["dpp_win_prob"]:5.1f}%  二黨中位 {r["dpp_two_party_median"]}')
