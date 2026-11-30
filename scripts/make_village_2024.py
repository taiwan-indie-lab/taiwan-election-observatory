"""2024 總統與區域立委：各村里得票（由中選會選舉資料庫 votedata.zip 的投開票所資料加總），寫入 data/village_2024.json。
用法：python -I scripts/make_village_2024.py <解壓後的 2024總統立委 資料夾（含 區域立委/、總統/）>
"""
import csv, json, sys, pathlib, collections
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1])
N = lambda s: s.replace("台", "臺").strip()
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}
PMAP = {"中國國民黨": "KMT", "民主進步黨": "DPP", "台灣民眾黨": "TPP", "無": "IND", "無黨籍及未經政黨推薦": "IND"}

def load(folder):
    rd = lambda f: list(csv.reader(open(SRC / folder / f, encoding="utf-8-sig")))
    party = {r[0]: r[1].strip() for r in rd("elpaty.csv")}
    base = {tuple(r[:5]): N(r[5]) for r in rd("elbase.csv")}
    cname = {(k[0], k[1]): v for k, v in base.items() if k[3] == "000" and k[4] == "0000" and k[2] == "00"}
    tname = {(k[0], k[1], k[3]): v for k, v in base.items() if k[3] != "000" and k[4] == "0000"}
    vname = {(k[0], k[1], k[3], k[4]): v for k, v in base.items() if k[4] != "0000"}
    cand = {}
    for r in rd("elcand.csv"):
        if len(r) > 15 and r[15].strip() == "Y":  # 副手
            continue
        cand[(r[0], r[1], r[2], r[5])] = (r[6].strip(), PMAP.get(party.get(r[7], ""), party.get(r[7], "")), r[14].strip() == "*")
    votes = collections.defaultdict(lambda: collections.defaultdict(int))
    area = {}
    for r in rd("elctks.csv"):
        if r[4] == "0000" or r[5] == "0000":
            continue
        key = (r[0], r[1], r[3], r[4])
        votes[key][(r[2], r[6])] += int(r[7]); area[key] = r[2]
    return cname, tname, vname, cand, votes, area

out = collections.defaultdict(lambda: collections.defaultdict(dict))
cn, tn, vn, cand, votes, area = load("區域立委")
for key, vs in votes.items():
    c = CID.get(cn.get((key[0], key[1]), ""))
    t, v = tn.get((key[0], key[1], key[2])), vn.get(key)
    if not (c and t and v):
        continue
    tot = sum(vs.values()) or 1
    rows = sorted(((cand.get((key[0], key[1], a, no), (f"#{no}", "IND", False)), n) for (a, no), n in vs.items()), key=lambda x: -x[1])
    out[c][t][v] = {"leg": int(area[key]), "L": [[x[0][0], x[0][1], round(x[1] / tot * 100, 2), 1 if x[0][2] else 0] for x in rows]}
cn, tn, vn, cand, votes, area = load("總統")
NAMEP = {"賴清德": "DPP", "侯友宜": "KMT", "柯文哲": "TPP"}
for key, vs in votes.items():
    c = CID.get(cn.get((key[0], key[1]), ""))
    t, v = tn.get((key[0], key[1], key[2])), vn.get(key)
    if not (c and t and v):
        continue
    tot = sum(vs.values()) or 1
    P = {}
    for (a, no), n in vs.items():
        nm = (cand.get((key[0], key[1], a, no)) or cand.get(("00", "000", "01", no)) or ("", "", False))[0]
        for k, p in NAMEP.items():
            if k in nm: P[p] = round(n / tot * 100, 2)
    out[c][t].setdefault(v, {})["P"] = P
n = sum(len(v) for ts in out.values() for v in ts.values())
print("villages", n, "with legislative", sum(1 for ts in out.values() for v in ts.values() for r in v.values() if "L" in r))
(ROOT / "data/village_2024.json").write_text(json.dumps({"_note": "2024 總統與區域立委各村里得票（中選會選舉資料庫 votedata.zip，投開票所加總）。leg=立委選區號；L=[姓名,政黨,得票率%,是否當選]；P=總統三黨得票率%。", "county": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
