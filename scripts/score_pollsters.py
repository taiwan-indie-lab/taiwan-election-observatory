"""民調機構評分：解析維基百科「2026年中華民國直轄市長及縣市長選舉民意調查」原始 wikitext，
取每縣市「最終對決」表格中，選前最後六週（調查結束 ≥ 2026-10-15）的民調，與實際開票比較。

誤差（通用）：民調中「實際第一名 ÷（第一名＋第二名）」 − 實際同一比例（百分點；正值＝高估當選人）
偏差（藍綠）：僅限民進黨在前兩名的縣市，民調綠營二黨得票 − 實際（正值＝高估民進黨）
評分：貝氏收縮 adj_mae =（MAE×n + 全體MAE×k）/（n+k），k=3；A<3、B<4.5、C<6、D≥6；weight=(全體MAE/adj_mae)²

用法：python -I scripts/score_pollsters.py <raw.txt 路徑>
（raw 取得：https://zh.wikipedia.org/w/index.php?title=2026年中華民國直轄市長及縣市長選舉民意調查&action=raw）
"""
import json, re, sys, statistics as st, pathlib
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
raw = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
counties = json.loads((ROOT / "data" / "counties.json").read_text(encoding="utf-8"))["counties"]
NAME = {c["name"]: c for c in counties}

ALIAS = {"世新民調": "世新大學", "世新大學民調": "世新大學", "佛光民調": "佛光大學", "艾普羅民調": "艾普羅", "年代民調": "年代",
         "鋒燦民調": "鋒燦", "鋒燦傳媒": "鋒燦", "雨晴民調": "雨晴", "TVBS民調中心": "TVBS", "ETtoday民調雲": "ETtoday",
         "聯合報民調": "聯合報", "大地民意研究": "大地民意", "大地民調": "大地民意", "精確民調": "精確民調", "全國公信力民調": "全國公信力",
         "山水民調": "山水", "震傳媒民調": "震傳媒", "信民協會民調": "信民協會", "趨勢民調": "趨勢", "故鄉市調民調": "故鄉市調"}

def clean(t):
    t = re.sub(r"<ref[^>]*/>", "", t)
    t = re.sub(r"<ref[^>]*>.*?</ref>", "", t, flags=re.S)
    t = re.sub(r"\{\{[^{}]*\}\}", "", t)
    t = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"'''?", "", t)
    if "|" in t and ("style=" in t or "rowspan" in t or "colspan" in t):
        t = t.split("|")[-1]
    return t.strip()

def num(t):
    m = re.search(r"(\d+(?:\.\d+)?)\s*%?", clean(t))
    return float(m.group(1)) if m else None

def end_date(t, year):
    t = clean(t)
    y = re.findall(r"(\d{4})年", t)
    if y: year = int(y[-1])
    md = re.findall(r"(\d{1,2})月(\d{1,2})日", t)
    if not md:
        md2 = re.findall(r"(\d{1,2})月(底|中|初)?", t)
        if not md2:
            return (year, None, 1), year
        day = {"底": 28, "中": 15, "初": 5}.get(md2[-1][1], 15)
        return (year, int(md2[-1][0]), day), year
    # 「11月1日至3日」：最後一個日期可能只有日
    last_m, last_d = int(md[-1][0]), int(md[-1][1])
    tail = re.search(r"至(\d{1,2})日\s*$", t)
    if tail and not re.search(r"至\d{1,2}月", t): last_d = int(tail.group(1))
    return (year, last_m, last_d), year

sections = re.split(r"^(==+)\s*(.+?)\s*\1\s*$", raw, flags=re.M)
cur_county = None
polls = []
for i in range(1, len(sections), 3):
    level, title, body = sections[i], sections[i + 1], sections[i + 2]
    if len(level) == 2:
        cur_county = title.strip() if title.strip() in NAME else None
        if not cur_county: continue
    if not cur_county: continue
    c = NAME[cur_county]; m = c["mayor2026"]
    # 只用欄位同時含實際前兩名的「最終對決」表（標題可能寫「無黨籍」而非人名，因此看欄位）
    for tbl in re.findall(r"\{\|(.*?)\n\|\}", body, flags=re.S):
        heads = [clean(h) for h in re.findall(r"^!(.*)$", tbl, flags=re.M)]
        rows = re.split(r"^\|-.*$", tbl, flags=re.M)[1:]
        try:
            wi = next(k for k, h in enumerate(heads) if m["winner"] in h)
            oi = next(k for k, h in enumerate(heads) if m["opp"] in h)
        except StopIteration:
            continue
        year = 2026
        prev_month = 0
        for r in rows:
            cells = []
            for line in r.strip().split("\n"):
                if line.startswith("|") and not line.startswith("|}"):
                    cells += [x for x in re.split(r"\|\|", line[1:])]
                elif cells:
                    cells[-1] += "\n" + line
            if len(cells) < max(wi, oi) + 1: continue
            pollster = clean(cells[0]).split("\n")[0].strip()
            pollster = ALIAS.get(pollster, pollster)
            explicit = bool(re.search(r"\d{4}年", clean(cells[1])))
            (y, mo, d), year = end_date(cells[1], year)
            if not explicit and mo and prev_month and mo < prev_month - 6: y = year = year + 1
            prev_month = mo or prev_month
            if not mo or (y, mo, d) < (2026, 10, 15) or y != 2026: continue
            w, o = num(cells[wi]), num(cells[oi])
            if not w or not o: continue
            polls.append({"county": cur_county, "pollster": pollster, "end": f"{y}-{mo:02d}-{d:02d}", "winner": m["winner"], "runner_up": m["opp"],
                          "winner_pct": w, "runner_up_pct": o, "dpp_in_top2": "DPP" in (m["party"], m["opp_party"]), "winner_is_dpp": m["party"] == "DPP"})

# 去重（同一筆民調可能出現在多張表）
_seen = set(); _u = []
for p in polls:
    key = (p["county"], p["pollster"], p["end"], p["winner_pct"], p["runner_up_pct"])
    if key not in _seen: _seen.add(key); _u.append(p)
polls = _u

# 誤差
for p in polls:
    m = NAME[p["county"]]["mayor2026"]
    act = m["share"] / (m["share"] + m["opp_share"]) * 100
    pred = p["winner_pct"] / (p["winner_pct"] + p["runner_up_pct"]) * 100
    p["pred_winner_2p"], p["actual_winner_2p"] = round(pred, 2), round(act, 2)
    p["error"] = round(pred - act, 2)
    p["winner_correct"] = p["winner_pct"] > p["runner_up_pct"]
    p["error_dpp"] = (round(p["error"] if p["winner_is_dpp"] else -p["error"], 2)) if p["dpp_in_top2"] else None

# 加入 TPOC（使用者提供的六都預測）
old = json.loads((ROOT / "data" / "pollster_track.json").read_text(encoding="utf-8"))
tpoc = next((x for x in old.get("pollsters", []) if "TPOC" in x["name"]), None)
by = {}
for p in polls:
    by.setdefault(p["pollster"], []).append(p)
if tpoc:
    for r in tpoc["races"]:
        win_dpp = r["actual_winner"] in ("何欣純", "陳亭妃", "賴瑞隆")
        by.setdefault("台灣議題研究中心（TPOC）", []).append({"county": r["city"], "error": r["error_dpp"] if win_dpp else -r["error_dpp"],
                                                       "error_dpp": r["error_dpp"], "winner_correct": r["winner_correct"]})
allerr = [abs(p["error"]) for v in by.values() for p in v]
mu, k = st.mean(allerr), 3
ratings = []
for name, v in by.items():
    mae = st.mean(abs(p["error"]) for p in v)
    bd = [p["error_dpp"] for p in v if p.get("error_dpp") is not None]
    adj = (mae * len(v) + mu * k) / (len(v) + k)
    ratings.append({"pollster": name, "n": len(v), "counties": sorted({p["county"] for p in v}), "mae": round(mae, 2),
                    "bias_dpp": round(st.mean(bd), 2) if bd else 0.0, "bias_n": len(bd),
                    "winner_hit": f'{sum(1 for p in v if p["winner_correct"])}/{len(v)}', "adj_mae": round(adj, 2)})
for r in ratings:
    q = r["adj_mae"]
    r["grade"] = "A" if q < 3 else "B" if q < 4.5 else "C" if q < 6 else "D"
    r["weight"] = round((mu / q) ** 2, 2)
ratings.sort(key=lambda r: (r["adj_mae"], -r["n"]))

out = {"_note": __doc__.strip(), "overall_mae": round(mu, 2), "n_polls": len(allerr),
       "source": "https://zh.wikipedia.org/zh-tw/2026年中華民國直轄市長及縣市長選舉民意調查（原始 wikitext，調查結束 ≥ 2026-10-15）；TPOC：使用者提供圖片",
       "coverage": sorted({p["county"] for p in polls}), "ratings": ratings, "polls": polls,
       "pollsters": old.get("pollsters", [])}
(ROOT / "data" / "pollster_track.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"民調 {len(polls)} 筆（+TPOC 6），縣市 {len(out['coverage'])}：{'、'.join(out['coverage'])}；全體 MAE {mu:.2f}")
for r in ratings:
    print(f"{r['grade']} {r['pollster']:<14} n={r['n']:<3} MAE={r['mae']:<5} adj={r['adj_mae']:<5} 偏差綠={r['bias_dpp']:+.2f}(n={r['bias_n']}) 勝負={r['winner_hit']} w={r['weight']}")
