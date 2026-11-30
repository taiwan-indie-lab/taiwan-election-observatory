"""2024 立委不分區政黨票：全國、各縣市、各鄉鎮市區、各村里得票（中選會選舉資料庫 votedata.zip 投開票所加總）。
輸出 data/partylist_2024.json（全國、縣市、鄉鎮）與 data/partylist_village_2024.json（村里，給村里地圖檔）。
用法：python -I scripts/make_partylist_2024.py <解壓後的 2024總統立委 資料夾（含 不分區政黨/）>
"""
import csv, json, sys, pathlib, collections
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1]) / "不分區政黨"
N = lambda s: s.replace("台", "臺").strip()
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}
CODE = {"民主進步黨": "DPP", "中國國民黨": "KMT", "台灣民眾黨": "TPP", "時代力量": "NPP", "台灣基進": "TSP", "台灣綠黨": "GPT", "親民黨": "PFP", "新黨": "NP", "小民參政歐巴桑聯盟": "OBS", "台灣維新": "TWR", "台灣團結聯盟": "TSU"}
rd = lambda f: list(csv.reader(open(SRC / f, encoding="utf-8-sig")))
base = {tuple(r[:5]): N(r[5]) for r in rd("elbase.csv")}
cname = {(k[0], k[1]): v for k, v in base.items() if k[3] == "000" and k[4] == "0000" and k[2] == "00" and k[0] != "00"}
tname = {(k[0], k[1], k[3]): v for k, v in base.items() if k[3] != "000" and k[4] == "0000"}
vname = {(k[0], k[1], k[3], k[4]): v for k, v in base.items() if k[4] != "0000"}
party = {r[5]: r[6].strip() for r in rd("elcand.csv")}
key = lambda no: CODE.get(party.get(no, ""), "OTH")
nat = collections.Counter(); cty = collections.defaultdict(collections.Counter); twn = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)); vil = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(collections.Counter)))
for r in rd("elctks.csv"):
    if r[4] == "0000" or r[5] == "0000":
        continue
    c = CID.get(cname.get((r[0], r[1]), "")); t = tname.get((r[0], r[1], r[3])); v = vname.get((r[0], r[1], r[3], r[4]))
    if not (c and t):
        continue
    k = key(r[6]); n = int(r[7])
    nat[k] += n; cty[c][k] += n; twn[c][t][k] += n
    if v: vil[c][t][v][k] += n
pct = lambda cnt: {k: round(v / (sum(cnt.values()) or 1) * 100, 2) for k, v in cnt.most_common() if v}
names = {v: k for k, v in CODE.items()}; names["OTH"] = "其他政黨"
tot = sum(nat.values())
print("total", tot, {k: round(v / tot * 100, 2) for k, v in nat.most_common(6)})
(ROOT / "data/partylist_2024.json").write_text(json.dumps({
    "_note": "2024 第 11 屆立委不分區政黨票得票率（%），全國、各縣市、各鄉鎮市區。來源：中選會選舉資料庫 votedata.zip（投開票所加總）。",
    "names": names, "total_votes": tot, "national": pct(nat), "county": {c: pct(v) for c, v in cty.items()},
    "town": {c: {t: pct(v) for t, v in ts.items()} for c, ts in twn.items()}}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(ROOT / "data/partylist_village_2024.json").write_text(json.dumps({"_note": "2024 不分區政黨票各村里得票率（%），只列前 5 黨。", "county": {c: {t: {v: dict(list(pct(cnt).items())[:5]) for v, cnt in vs.items()} for t, vs in ts.items()} for c, ts in vil.items()}},
    ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
