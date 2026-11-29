"""縣市議員選區地圖：依中選會 2026 地方選舉開票網站的選區定義（各選區包含的鄉鎮市區），把 taiwan-atlas 鄉鎮市區圖合併成議員選區（site/geo/council.js），
並輸出各選區候選人得票與當選人（data/council_districts.json），同時以官方當選名單更新各縣市議會席次（data/counties.json 的 council2026）。
用法：python -I scripts/make_council_geo.py <towns-10t.json> <council.json（由中選會開票頁抓取）>
說明：竹北市、新竹市東區、北區在中選會資料中由兩個選區分享（依村里劃分），地圖上合併為「1+2」這類共同區塊；原住民選區不是地理選區，不畫入地圖，另列名單。
"""
import json, math, sys, pathlib, collections
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
topo = json.load(open(sys.argv[1], encoding="utf-8"))
council = json.load(open(sys.argv[2], encoding="utf-8"))
N = lambda s: s.replace("台", "臺")
counties = json.load(open(ROOT / "data/counties.json", encoding="utf-8"))
CID = {N(c["name"]): c["id"] for c in counties["counties"]}

# ---- 鄉鎮 → 選區（遇到共用鄉鎮就把相關選區合併成一組） ----
town_d = collections.defaultdict(set)
for cname, lst in council.items():
    cid = CID[N(cname)]
    for x in lst:
        if x["kind"] == "geo":
            for t in x["towns"]:
                town_d[(cid, N(t))].add(x["no"])
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
for (cid, t), ds in town_d.items():
    ds = sorted(ds)
    for d in ds[1:]:
        parent[find((cid, d))] = find((cid, ds[0]))
groups = collections.defaultdict(set)
for (cid, t), ds in town_d.items():
    for d in ds:
        groups[find((cid, d))].add(d)
gkey = {}
for root, ds in groups.items():
    k = f"{root[0]}-{'+'.join(str(d) for d in sorted(ds))}"
    for d in ds:
        gkey[(root[0], d)] = k
town_key = {(cid, t): gkey[(cid, min(ds))] for (cid, t), ds in town_d.items()}
print("map groups", len(set(gkey.values())), "merged:", sorted({k for k in gkey.values() if "+" in k}))

# ---- 合併鄉鎮邊界 ----
geoms = topo["objects"]["towns"]["geometries"]
assign = []
for g in geoms:
    p = g["properties"]; cid = CID.get(N(p["COUNTYNAME"]))
    assign.append(None if p["TOWNNAME"] == "烏坵鄉" else town_key.get((cid, N(p["TOWNNAME"]))))
miss = [geoms[i]["properties"]["COUNTYNAME"] + geoms[i]["properties"]["TOWNNAME"] for i, a in enumerate(assign) if a is None and geoms[i]["properties"]["TOWNNAME"] != "烏坵鄉"]
print("towns without district:", miss)

def garcs(g):
    polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]] if g["type"] == "Polygon" else []
    return [ring for poly in polys for ring in poly]
users = collections.defaultdict(list)
for i, g in enumerate(geoms):
    for ring in garcs(g):
        for a in ring:
            users[a if a >= 0 else ~a].append(i)
q = []
for a in topo["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy; pts.append((x, y))
    q.append(pts)
sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]
arc = lambda a: q[a] if a >= 0 else q[~a][::-1]
rings_by = collections.defaultdict(list)
for key in set(k for k in assign if k):
    segs = []
    for i, g in enumerate(geoms):
        if assign[i] != key:
            continue
        for ring in garcs(g):
            for a in ring:
                if [assign[j] for j in users[a if a >= 0 else ~a]].count(key) == 1:
                    segs.append(arc(a))
    start = collections.defaultdict(list)
    for s in segs:
        start[s[0]].append(s)
    used = set()
    for s in segs:
        if id(s) in used:
            continue
        ring = list(s); used.add(id(s))
        while ring[-1] != ring[0]:
            nxt = next((c for c in start.get(ring[-1], []) if id(c) not in used), None)
            if nxt is None:
                break
            used.add(id(nxt)); ring.extend(nxt[1:])
        rings_by[key].append(ring)

COSLAT = math.cos(math.radians(23.7)); K = 560 / ((122.1 - 119.3) * COSLAT)
MAIN = (119.3, 25.35, K, 0, 0); INSET = {"KIN": (118.18, 24.53, K * 1.4, 14, 46), "LIE": (119.88, 26.42, K * 1.1, 14, 150)}
H = (25.35 - 21.85) * K
out, label, bbox = {}, {}, {}
for key, rings in sorted(rings_by.items()):
    box = INSET.get(key.split("-")[0], MAIN)
    parts, best, xs, ys = [], (0, 0, 0), [], []
    for r in rings:
        pts = [(((X * sx + tx) - box[0]) * COSLAT * box[2] + box[3], (box[1] - (Y * sy + ty)) * box[2] + box[4]) for X, Y in r]
        simp = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - simp[-1][0]) + abs(p[1] - simp[-1][1]) > 0.5:
                simp.append(p)
        if len(simp) < 3:
            continue
        A2 = sum(simp[i - 1][0] * simp[i][1] - simp[i][0] * simp[i - 1][1] for i in range(len(simp)))
        if abs(A2) / 2 < 0.02:
            continue
        parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in simp) + "Z")
        xs += [p[0] for p in simp]; ys += [p[1] for p in simp]
        if abs(A2) / 2 > best[0]:
            cx = sum((simp[i - 1][0] + simp[i][0]) * (simp[i - 1][0] * simp[i][1] - simp[i][0] * simp[i - 1][1]) for i in range(len(simp))) / (3 * A2)
            cy = sum((simp[i - 1][1] + simp[i][1]) * (simp[i - 1][0] * simp[i][1] - simp[i][0] * simp[i - 1][1]) for i in range(len(simp))) / (3 * A2)
            best = (abs(A2) / 2, cx, cy)
    out[key] = "".join(parts); label[key] = [round(best[1], 1), round(best[2], 1)]
    bbox[key] = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]
dst = ROOT / "site/geo/council.js"
dst.write_text("window.TW_COUNCIL = " + json.dumps({"viewBox": [0, 0, 560, round(H)], "paths": out, "label": label, "bbox": bbox}, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print("wrote", dst, dst.stat().st_size // 1024, "KB; shapes", len(out))

# ---- 選區資料 ----
data = {}
seat_by = collections.defaultdict(collections.Counter)
for cname, lst in council.items():
    cid = CID[N(cname)]
    for x in lst:
        cands = sorted(x["cands"], key=lambda r: -r[3])
        for r in cands:
            if r[4]:
                p = r[1] if r[1] in ("KMT", "DPP", "TPP", "IND") else "other"
                seat_by[cid][p] += 1
        data.setdefault(cid, []).append({"no": x["no"], "kind": x["kind"], "towns": [N(t) for t in x["towns"]], "seats": x["seats"],
                                          "map": gkey.get((cid, x["no"])), "cands": cands})
(ROOT / "data/council_districts.json").write_text(json.dumps({
    "_note": "2026 縣市議員各選區：候選人 [姓名, 政黨, 得票率%, 得票數, 是否當選]；kind=geo 地理選區、plain 平地原住民、mountain 山地原住民；map=地圖上的區塊（共用鄉鎮的選區合併）。來源：中選會 2026 地方選舉開票網站（資料時間 11/29 00:21）。",
    "source": "https://vote.cec.gov.tw/2026-local/zh-TW/index.html", "county": data}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
# 以官方當選名單更新各縣市議會席次
for c in counties["counties"]:
    s = seat_by.get(c["id"])
    if not s:
        continue
    total = sum(x["seats"] or 0 for x in data[c["id"]])
    c["council2026"] = {"total": total, "KMT": s.get("KMT", 0), "DPP": s.get("DPP", 0), "TPP": s.get("TPP", 0), "IND": s.get("IND", 0), "other": s.get("other", 0)}
counties["councils2026"]["per_county_source"] = "中選會 2026 地方選舉開票網站各選區當選名單（官方，取代先前僅列前三大黨的非官方資料）"
(ROOT / "data/counties.json").write_text(json.dumps(counties, ensure_ascii=False, indent=1), encoding="utf-8")
print("council districts", sum(len(v) for v in data.values()), "counties updated", len(seat_by))
