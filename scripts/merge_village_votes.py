"""合併中選會 2026 投開票所加總到村里的結果（縣市長、議員、鄉鎮市長）→ data/village_votes.json（以縣市代碼為鍵）。
用法：python -I scripts/merge_village_votes.py <village_votes.json> [<village_votes_OTHER.json>] [<village_votes_TD.json>] ...
"""
import json, sys, pathlib
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
import unicodedata
# 中選會用相容字（如 U+2F8EB 檨）與造字（U+FB56F＝塭）→ 統一成標準字
PUA = {"󻕯": "塭"}
N = lambda s: "".join(PUA.get(ch, ch) for ch in unicodedata.normalize("NFC", s)).replace("台", "臺")
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}
out = {}
for f in sys.argv[1:]:
    p = pathlib.Path(f)
    if not p.exists():
        print("skip", f); continue
    for cn, ts in json.load(open(p, encoding="utf-8")).items():
        for t, vs in ts.items():
            for v, rec in vs.items():
                tgt = out.setdefault(CID[N(cn)], {}).setdefault(N(t), {}).setdefault(N(v), {})
                for k, rows in rec.items():
                    tgt[k] = [r[:3] for r in rows[:15]] if isinstance(rows, list) else rows
n = sum(len(v) for ts in out.values() for v in ts.values())
print("villages", n, {k: sum(1 for ts in out.values() for vs in ts.values() for r in vs.values() if k in r) for k in ("mayor", "council", "town", "rep")})
(ROOT / "data/village_votes.json").write_text(json.dumps({"_note": "2026 縣市長（mayor）、議員（council，council_no=選區）、鄉鎮市長（town）、鄉鎮市民代表（rep，rep_no=選區）各村里得票 [姓名, 政黨, 得票率%]；由中選會 2026 開票網站各投開票所結果依所屬村里加總（同一投開票所跨村里時平均分配）。", "county": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
