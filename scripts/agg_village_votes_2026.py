"""把 data/inbox/cec26/raw.jsonl（各投開票所結果）加總到村里，只留下「驗證通過」的鄉鎮市區：
1) 該鄉鎮該選舉的投開票所全部抓到；
2) 各村里加總後的縣市長（及鄉鎮市長）得票率與官方各區結果（data/districts.json）相差都 < 0.06 個百分點。
輸出 data/inbox/cec26/village_votes_VERIFIED.json，接著執行：
  python -I scripts/merge_village_votes.py data/inbox/cec26/village_votes_VERIFIED.json
  python -I scripts/make_villages.py data/inbox/nlsc/villages_1151126.json
"""
import json, pathlib, collections, sys
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data" / "inbox" / "cec26"
N = lambda s: s.replace("台", "臺")
st2v = {tuple(k.split("|")): v for k, v in json.load(open(D / "st2v_2026.json", encoding="utf-8")).items()}
town_st = collections.defaultdict(set)
for (c, t, s) in st2v: town_st[(c, t)].add(s)
recs, got = [], collections.defaultdict(set)
for line in open(D / "raw.jsonl", encoding="utf-8"):
    r = json.loads(line); recs.append(r); got[(r["race"], r["c"], r["t"])].add(r["s"])
complete = {k for k, v in got.items() if v >= town_st[(k[1], k[2])]}

agg = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float))); nos = {}
for r in recs:
    if (r["race"], r["c"], r["t"]) not in complete: continue
    vs = st2v.get((r["c"], r["t"], r["s"]), [])
    for v in vs:
        for name, p, n in r["rows"]:
            agg[(r["c"], r["t"], v)][r["race"]][(name, p)] += n / len(vs)
        if r["no"] is not None: nos[(r["c"], r["t"], v, r["race"])] = r["no"]
allv = {}
for (c, tn, v), races in agg.items():
    rec = {}
    for race, cand in races.items():
        tot = sum(cand.values()) or 1
        rec[race] = [[n, p, round(x / tot * 100, 2), round(x)] for (n, p), x in sorted(cand.items(), key=lambda kv: -kv[1])]
        if (c, tn, v, race) in nos: rec[f"{race}_no"] = nos[(c, tn, v, race)]
    allv.setdefault(c, {}).setdefault(tn, {})[v] = rec

dist = json.load(open(ROOT / "data/districts.json", encoding="utf-8"))["county"]
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}
def ok(vils, race, ref):
    tot = collections.Counter()
    for v in vils.values():
        for n, p, pct, x in v.get(race, []): tot[n] += x
    s = sum(tot.values())
    return s > 0 and all(abs(tot[c[0]] / s * 100 - c[2]) < 0.06 for c in ref)
out, drop = {}, []
for cn, towns in allv.items():
    for tn, vils in towns.items():
        dd = dist.get(CID[N(cn)], {}).get(tn, {})
        checks = [(r, dd[k]) for r, k in (("mayor", "mayor2026"), ("town", "township2026")) if k in dd and any(r in v for v in vils.values())]
        if not checks or not all(ok(vils, r, ref) for r, ref in checks): drop.append(f"{cn}{tn}"); continue
        out.setdefault(cn, {})[tn] = vils
json.dump(out, open(D / "village_votes_VERIFIED.json", "w", encoding="utf-8"), ensure_ascii=False)
print("dropped:", drop)
print("verified towns", sum(len(t) for t in out.values()), "/", len(town_st), "dropped", len(drop))
print({c: len(t) for c, t in out.items()})
