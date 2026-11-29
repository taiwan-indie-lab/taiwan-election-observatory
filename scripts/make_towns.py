"""把 taiwan-atlas 的鄉鎮市區 TopoJSON 轉成各縣市獨立的 SVG 地圖（site/geo/towns.js，網站按需載入）。
來源：taiwan-atlas（MIT，https://github.com/dkaoster/taiwan-atlas），內政部國土測繪中心公開圖資。
用法：python -I scripts/make_towns.py <towns-10t.json 路徑>
每個縣市各自投影、縮放到 400 寬的框；烏坵（金門縣）因距離太遠不畫。
"""
import json, math, sys, pathlib
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = json.load(open(sys.argv[1], encoding="utf-8"))
NAME2ID = {c["name"]: c["id"] for c in json.load(open(ROOT / "data" / "counties.json", encoding="utf-8"))["counties"]}
fix = lambda s: s.replace("台", "臺")

sx, sy = src["transform"]["scale"]; tx, ty = src["transform"]["translate"]
arcs = []
for a in src["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
    arcs.append(pts)

def rings(geom):
    polys = geom["arcs"] if geom["type"] == "MultiPolygon" else [geom["arcs"]]
    for poly in polys:
        for ring in poly:
            pts = []
            for i in ring:
                p = arcs[i] if i >= 0 else arcs[~i][::-1]
                pts.extend(p if not pts else p[1:])
            yield pts

by = {}
for g in src["objects"]["towns"]["geometries"]:
    pr = g["properties"]
    cid = NAME2ID.get(pr["COUNTYNAME"]) or NAME2ID.get(fix(pr["COUNTYNAME"]))
    if not cid:
        print("unknown county", pr["COUNTYNAME"]); continue
    if pr["TOWNNAME"] == "烏坵鄉":
        continue
    by.setdefault(cid, []).append((fix(pr["TOWNNAME"]), list(rings(g))))

W = 400
out = {}
for cid, towns in by.items():
    lons = [p[0] for _, rs in towns for r in rs for p in r]; lats = [p[1] for _, rs in towns for r in rs for p in r]
    lat0 = (min(lats) + max(lats)) / 2; cl = math.cos(math.radians(lat0))
    w = (max(lons) - min(lons)) * cl; h = max(lats) - min(lats)
    k = min(W / w, 460 / h)
    proj = lambda lon, lat: ((lon - min(lons)) * cl * k + 4, (max(lats) - lat) * k + 4)
    paths, cent = {}, {}
    for name, rs in towns:
        segs, best = [], (0, 0, 0)
        for r in rs:
            pts = [proj(*p) for p in r]
            simp = [pts[0]]
            for p in pts[1:]:
                if abs(p[0] - simp[-1][0]) + abs(p[1] - simp[-1][1]) > 1.4:
                    simp.append(p)
            if len(simp) < 3:
                continue
            segs.append("M" + "L".join(f"{x:.0f},{y:.0f}" for x, y in simp) + "Z")
            a = abs(sum(simp[i][0] * simp[i - 1][1] - simp[i - 1][0] * simp[i][1] for i in range(len(simp)))) / 2
            if a > best[0]:
                best = (a, sum(p[0] for p in simp) / len(simp), sum(p[1] for p in simp) / len(simp))
        paths[name] = "".join(segs); cent[name] = [round(best[1], 1), round(best[2], 1), round(best[0])]
    out[cid] = {"viewBox": [0, 0, round(w * k + 8), round(h * k + 8)], "paths": paths, "label": cent}

dst = ROOT / "site" / "geo" / "towns.js"
dst.write_text("window.TW_TOWNS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print("wrote", dst, dst.stat().st_size // 1024, "KB; counties", len(out), "towns", sum(len(v["paths"]) for v in out.values()))
