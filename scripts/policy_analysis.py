"""由資料自動產生「AI 分析」文字（不呼叫任何 AI API，每次 build 時重算）：
- mayor_analysis：各縣市 2026 縣市長結果 × 政見主軸 × 2024 總統對照 × 2028 縣市傾向。
規則：只用 data/*.json 裡已有出處的數字與政見，不加入未經查證的說法。
"""
import json, pathlib, collections

TOPICS = [
    ("交通建設", ("捷運", "輕軌", "鐵路", "高鐵", "交通", "道路", "公車", "停車", "機場", "港", "橋", "快速道路", "國道", "鐵道")),
    ("育兒教育", ("育兒", "托育", "生育", "幼兒", "幼", "教育", "學校", "營養午餐", "午餐", "學童", "0到", "0至", "兒童", "青年", "學生")),
    ("長照醫療", ("長照", "醫療", "醫院", "健康", "疫苗", "高齡", "長者", "老人", "敬老", "失智", "照顧")),
    ("產業經濟", ("產業", "經濟", "AI", "半導體", "科技", "園區", "就業", "投資", "觀光", "農", "漁", "商圈", "招商", "數位")),
    ("住宅都更", ("住宅", "社宅", "都更", "租屋", "房", "危老", "居住")),
    ("福利津貼", ("津貼", "補助", "免費", "加碼", "發放", "現金", "敬老金", "紅利")),
    ("治安防災", ("治安", "防災", "韌性", "消防", "警", "淹水", "排水", "地震")),
    ("環境能源", ("環境", "空污", "綠能", "能源", "減碳", "垃圾", "公園", "綠地", "河川")),
]


def topics(points):
    c = collections.Counter()
    for p in points:
        for name, kws in TOPICS:
            if any(k in p for k in kws):
                c[name] += 1
    return [k for k, _ in c.most_common(3)]


def build(D):
    pol_p = D / "policies.json"
    if not pol_p.exists():
        return
    pol = json.loads(pol_p.read_text(encoding="utf-8"))
    cs = {c["id"]: c for c in json.loads((D / "counties.json").read_text(encoding="utf-8"))["counties"]}
    fc = json.loads((D / "forecast.json").read_text(encoding="utf-8"))
    pvi, det = fc.get("county_pvi", {}), fc.get("county_detail", {})
    PN = {"DPP": "民進黨", "KMT": "國民黨", "TPP": "民眾黨", "IND": "無黨籍"}
    out = {}
    for cid, L in (pol.get("mayors2026") or {}).items():
        c = cs.get(cid)
        if not c or not L:
            continue
        m = c.get("mayor2026") or {}
        w = next((x for x in L if x.get("elected")), L[0])
        r = next((x for x in L if x is not w), None)
        s = []
        gap = (w["share"] - r["share"]) if r else None
        pn = lambda x: PN.get(x["party"], x.get("party_name") or "無黨籍")
        s.append(f"{w['name']}（{pn(w)}）以 {w['share']:.2f}% 當選" + (f"，領先{r['name']}（{pn(r)}）{gap:.1f} 個百分點" if r else "") +
                 ("，" + ("差距不到 1 點、屬極接近選戰" if gap is not None and gap < 1 else "差距在 5 點內、屬激戰" if gap is not None and gap < 5 else "屬明顯勝出") if gap is not None else "") +
                 ("；此席政黨輪替。" if m.get("flip") else "。"))
        tw, tr = topics(w.get("points", [])), topics(r.get("points", [])) if r else []
        if tw:
            both = [t for t in tw if t in tr]
            s.append(f"當選人政見主軸：{'、'.join(tw)}" + (f"；雙方都主打{'、'.join(both)}，差異較在執行方式與財源" if both else (f"；對手則偏重{'、'.join(tr)}" if tr else "")) + "。")
        p24 = c.get("pres2024") or {}
        if p24 and w["party"] in ("DPP", "KMT"):
            # 同一把尺：綠營「二陣營得票率」。2024 總統把柯文哲票依模型流向（to_dpp／to_opp）分配；2026 縣市長取綠、藍兩大候選人
            T = fc.get("assumptions", {}).get("tpp_transfer", {"to_dpp": 0.22, "to_opp": 0.62})
            d24 = p24.get("DPP", 0) + p24.get("TPP", 0) * T["to_dpp"]; o24 = p24.get("KMT", 0) + p24.get("TPP", 0) * T["to_opp"]
            g24 = d24 / (d24 + o24) * 100 if d24 + o24 else None
            dv = sum(x["share"] for x in L if x["party"] == "DPP"); kv = sum(x["share"] for x in L if x["party"] == "KMT")
            if g24 is not None and dv and kv:
                g26 = dv / (dv + kv) * 100; diff = g26 - g24
                lead = "民進黨" if diff > 0 else "國民黨"
                s.append(f"以綠營二陣營得票率比較：2024 總統約 {g24:.1f}%（柯文哲票依流向估計分配），2026 縣市長 {g26:.1f}%，" +
                         (f"差距 {abs(diff):.1f} 點、與總統盤相近。" if abs(diff) < 3 else f"{lead}多拿約 {abs(diff):.1f} 點，候選人與地方因素影響明顯。"))
        lean = pvi.get(cid)
        if lean is not None:
            tag = "偏綠" if lean > 3 else "偏藍" if lean < -3 else "藍綠相近的搖擺區"
            s.append(f"2028 模型把本縣市歸為{tag}（傾向值 {lean:+.1f}，正值偏綠）" +
                     "；縣市長政見若在任內兌現，將影響執政黨在地評價，但總統選情主要仍由全國議題與藍白是否合作決定。")
        out[cid] = "".join(s)
    pol["mayor_analysis"] = out
    pol_p.write_text(json.dumps(pol, ensure_ascii=False, indent=1), encoding="utf-8")
