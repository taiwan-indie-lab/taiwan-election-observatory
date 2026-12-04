"""把 2026 縣市長各村里得票（中選會投開票所加總、已驗證）依村里所屬立委選區（第 11 屆）再加總
→ data/legis_2026mayor.json：每個立委選區的 2026 縣市長 綠／藍／其他 得票率與涵蓋村里比例。
用途：立委補選與 2028 區域立委的「最新一次真實投票」基準。
用法：python -I scripts/make_legis_2026mayor.py
"""
import json, pathlib, collections, sys, unicodedata
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
N = lambda s: unicodedata.normalize("NFC", s).replace("\U000fb56f", "塭").replace("台", "臺")
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}
v24 = json.load(open(ROOT / "data/village_2024.json", encoding="utf-8"))["county"]
# 2024 年後新設／調整的村里沒有 2024 對照：若所在鄉鎮市區只屬一個立委選區，就用該選區
TL = {c: {N(t): x.get("legis") or [] for t, x in ts.items()} for c, ts in json.load(open(ROOT / "data/districts.json", encoding="utf-8"))["county"].items()}
src = ROOT / "data/inbox/cec26/village_votes_VERIFIED.json"
vv = json.load(open(src, encoding="utf-8"))
agg = collections.defaultdict(collections.Counter); nv = collections.Counter(); nall = collections.Counter()
for cid, ts in v24.items():
    for t, vs in ts.items():
        for v, r in vs.items():
            if r.get("leg"): nall[(cid, r["leg"])] += 1
for cn, ts in vv.items():
    cid = CID[N(cn)]
    for t, vs in ts.items():
        for v, rec in vs.items():
            leg = (v24.get(cid, {}).get(N(t), {}).get(N(v)) or {}).get("leg")
            if not leg and len(TL.get(cid, {}).get(N(t), [])) == 1:
                leg = TL[cid][N(t)][0]; nall[(cid, leg)] += 1  # 新村里也計入分母
            if not leg or "mayor" not in rec: continue
            nv[(cid, leg)] += 1
            for name, party, pct, votes in rec["mayor"]:
                agg[(cid, leg)][party if party in ("DPP", "KMT") else "OTH"] += votes
out = {}
for (cid, leg), c in agg.items():
    tot = sum(c.values())
    out[f"{cid}-{leg}"] = {"DPP": round(c["DPP"] / tot * 100, 2), "KMT": round(c["KMT"] / tot * 100, 2), "OTH": round(c["OTH"] / tot * 100, 2),
                           "votes": tot, "coverage": round(nv[(cid, leg)] / max(1, nall[(cid, leg)]) * 100, 1)}
(ROOT / "data/legis_2026mayor.json").write_text(json.dumps({"_note": "2026 縣市長得票依第 11 屆立委選區加總（中選會投開票所結果→村里→選區）。coverage＝有驗證過各里得票的村里比例；低於 100% 時僅供參考。", "districts": out}, ensure_ascii=False, indent=1), encoding="utf-8")
print("districts", len(out), "full coverage", sum(1 for x in out.values() if x["coverage"] >= 99.9))
