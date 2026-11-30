"""2024 平地原住民、山地原住民立委：各縣市、各鄉鎮市區得票（中選會選舉資料庫 votedata.zip 投開票所加總）→ data/indigenous_2024.json
用法：python -I scripts/make_indigenous_2024.py <解壓後的 2024總統立委 資料夾（含 平地立委/、山地立委/）>
"""
import csv, json, sys, pathlib, collections
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1])
N = lambda s: s.replace("台", "臺").strip()
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}
PMAP = {"中國國民黨": "KMT", "民主進步黨": "DPP", "台灣民眾黨": "TPP", "無": "IND", "無黨籍及未經政黨推薦": "IND"}
out = {}
for key, folder in (("plain", "平地立委"), ("mountain", "山地立委")):
    rd = lambda f: list(csv.reader(open(SRC / folder / f, encoding="utf-8-sig")))
    party = {r[0]: r[1].strip() for r in rd("elpaty.csv")}
    base = {tuple(r[:5]): N(r[5]) for r in rd("elbase.csv")}
    cname = {(k[0], k[1]): v for k, v in base.items() if k[3] == "000" and k[4] == "0000" and k[2] == "00" and k[0] != "00"}
    tname = {(k[0], k[1], k[3]): v for k, v in base.items() if k[3] != "000" and k[4] == "0000"}
    cands = {}
    for r in rd("elcand.csv"):
        cands[r[5]] = {"no": int(r[5]), "name": r[6].strip(), "party": PMAP.get(party.get(r[7], ""), party.get(r[7], "")), "elected": r[14].strip() == "*"}
    cty = collections.defaultdict(lambda: collections.defaultdict(int)); twn = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(int)))
    for r in rd("elctks.csv"):
        if r[4] == "0000" or r[5] == "0000":
            continue
        c = CID.get(cname.get((r[0], r[1]), "")); t = tname.get((r[0], r[1], r[3]))
        if not c or not t:
            continue
        cty[c][r[6]] += int(r[7]); twn[c][t][r[6]] += int(r[7])
    tot = collections.Counter()
    for c in cty.values():
        for no, n in c.items(): tot[no] += n
    allv = sum(tot.values())
    for no, cd in cands.items():
        cd["votes"] = tot.get(no, 0); cd["pct"] = round(tot.get(no, 0) / allv * 100, 2) if allv else 0
    out[key] = {"seats": 3, "total_votes": allv, "cands": sorted(cands.values(), key=lambda x: -x["votes"]),
                "county": {c: dict(v) for c, v in cty.items()}, "town": {c: {t: dict(v) for t, v in ts.items()} for c, ts in twn.items()}}
    print(key, "votes", allv, "elected", [x["name"] for x in out[key]["cands"] if x["elected"]], "towns", sum(len(v) for v in twn.values()))
(ROOT / "data/indigenous_2024.json").write_text(json.dumps({"_note": "2024 第 11 屆平地原住民、山地原住民立委（全國不分區域，各 3 席）各縣市、各鄉鎮市區得票數（以候選人號次為鍵）。來源：中選會選舉資料庫 votedata.zip。", **out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
