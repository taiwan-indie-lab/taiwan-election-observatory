"""村里地圖：把 taiwan-atlas 村里 TopoJSON 轉成每個縣市一個檔（site/geo/villages/<縣市代碼>.js，網站點鄉鎮市區時才載入）。
用法：python -I scripts/make_villages.py <villages-10t.json>（若有 data/village_chiefs.json，一併寫入各村里長候選人得票 "r"）
每個縣市自己投影（寬約 900），輸出 {鄉鎮: {"bbox": [...], "v": {村里: path}}}。
"""
import json, math, sys, pathlib, collections
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
topo = json.load(open(sys.argv[1], encoding="utf-8"))
N = lambda s: s.replace("台", "臺")
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}
sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]
arcs = []
for a in topo["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
    arcs.append(pts)
def rings(g):
    polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]] if g["type"] == "Polygon" else []
    for poly in polys:
        for ring in poly:
            pts = []
            for i in ring:
                p = arcs[i] if i >= 0 else arcs[~i][::-1]
                pts.extend(p if not pts else p[1:])
            yield pts
by = collections.defaultdict(list)
for g in topo["objects"]["villages"]["geometries"]:
    p = g["properties"]
    if p["TOWNNAME"] == "烏坵鄉" or not p.get("VILLNAME"):
        continue
    by[CID[N(p["COUNTYNAME"])]].append((N(p["TOWNNAME"]), N(p["VILLNAME"]), list(rings(g))))
VC = {}
_vc = ROOT / "data/village_chiefs.json"
if _vc.exists():
    VC = json.load(open(_vc, encoding="utf-8"))["county"]
dst = ROOT / "site/geo/villages"; dst.mkdir(parents=True, exist_ok=True)
total = 0
unmatched = []
for cid, items in by.items():
    lons = [q[0] for *_, rs in items for r in rs for q in r]; lats = [q[1] for *_, rs in items for r in rs for q in r]
    cl = math.cos(math.radians((min(lats) + max(lats)) / 2))
    k = 900 / max((max(lons) - min(lons)) * cl, (max(lats) - min(lats)))
    out = {}
    for town, vill, rs in items:
        segs, xs, ys = [], [], []
        for r in rs:
            pts = [((lo - min(lons)) * cl * k, (max(lats) - la) * k) for lo, la in r]
            simp = [pts[0]]
            for q in pts[1:]:
                if abs(q[0] - simp[-1][0]) + abs(q[1] - simp[-1][1]) > 0.6:
                    simp.append(q)
            if len(simp) < 3:
                continue
            segs.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in simp) + "Z")
            xs += [q[0] for q in simp]; ys += [q[1] for q in simp]
        if not segs:
            continue
        T = out.setdefault(town, {"bbox": [1e9, 1e9, -1e9, -1e9], "v": {}})
        T["v"][vill] = T["v"].get(vill, "") + "".join(segs)
        T["bbox"] = [min(T["bbox"][0], min(xs)), min(T["bbox"][1], min(ys)), max(T["bbox"][2], max(xs)), max(T["bbox"][3], max(ys))]
    for town, T in out.items():
        T["bbox"] = [round(v, 1) for v in T["bbox"]]
        res = VC.get(cid, {}).get(town, {})
        def look(v):
            if v in res: return res[v]
            vv = v.replace("[", "").replace("]", "")
            for a, b in (("豊", "豐"), ("壳", "殼"), ("檨", "樣"), ("恆", "恒"), ("峯", "峰"), ("双", "雙")):
                if vv.replace(a, b) in res: return res[vv.replace(a, b)]
            # 異體字：同長度、只差一個字
            cand = [k for k in res if len(k) == len(vv) and sum(a != b for a, b in zip(k, vv)) == 1 and k[-1] == vv[-1]]
            return res[cand[0]] if len(cand) == 1 else []
        T["r"] = {v: look(v) for v in T["v"]}
        unmatched.extend(f"{town}{v}" for v in T["v"] if not T["r"][v])
    f = dst / f"{cid}.js"
    f.write_text(f"(window.TW_VILL=window.TW_VILL||{{}})[{json.dumps(cid)}]=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    total += f.stat().st_size
print("wrote", len(by), "files,", total // 1024, "KB total; villages without result:", len(unmatched), unmatched)
