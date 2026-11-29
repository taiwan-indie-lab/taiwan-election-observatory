"""把 taiwan-atlas 的 TopoJSON 轉成網站用的 SVG 路徑（site/geo/taiwan.js）。
來源：taiwan-atlas（MIT，https://github.com/dkaoster/taiwan-atlas），內政部國土測繪中心公開圖資。
用法：python -I scripts/make_geo.py <counties-10t.json 路徑>
主島與澎湖用同一投影；金門、連江放在左上角的小框（inset）。
"""
import json, math, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
src = json.load(open(sys.argv[1], encoding="utf-8"))
NAME2ID = {c["name"]: c["id"] for c in json.load(open(ROOT / "data" / "counties.json", encoding="utf-8"))["counties"]}

sx, sy = src["transform"]["scale"]
tx, ty = src["transform"]["translate"]
arcs = []
for a in src["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy
        pts.append((x * sx + tx, y * sy + ty))
    arcs.append(pts)

def arc_pts(i):
    return arcs[i] if i >= 0 else arcs[~i][::-1]

def rings(geom):
    polys = geom["arcs"] if geom["type"] == "MultiPolygon" else [geom["arcs"]]
    for poly in polys:
        for ring in poly:
            pts = []
            for i in ring:
                p = arc_pts(i)
                pts.extend(p if not pts else p[1:])
            yield pts

COSLAT = math.cos(math.radians(23.7))
def proj(lon, lat, box):
    (lon0, lat0, k, ox, oy) = box
    return ((lon - lon0) * COSLAT * k + ox, (lat0 - lat) * k + oy)

# 主框：經度 119.3–122.1、緯度 21.85–25.35；寬 560
MAIN = (119.3, 25.35, 560 / ((122.1 - 119.3) * COSLAT), 0, 0)
H = (25.35 - 21.85) * MAIN[2]
INSET = {  # 金門、連江：各自的小框
    "KIN": (118.18, 24.53, 560 / ((122.1 - 119.3) * COSLAT) * 1.4, 14, 46),
    "LIE": (119.88, 26.42, 560 / ((122.1 - 119.3) * COSLAT) * 1.1, 14, 150),
}

def path_for(cid, geom):
    box = INSET.get(cid, MAIN)
    out = []; xs = []; ys = []
    for ring in rings(geom):
        if cid == "KIN" and sum(p[0] for p in ring) / len(ring) > 119:
            continue  # 烏坵（行政上屬金門縣，地理上遠離金門本島）不畫入小框
        pts = [proj(lon, lat, box) for lon, lat in ring]
        simp = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - simp[-1][0]) + abs(p[1] - simp[-1][1]) > 1.1:
                simp.append(p)
        if len(simp) < 3:
            continue
        out.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in simp) + "Z")
        xs += [p[0] for p in simp]; ys += [p[1] for p in simp]
    return "".join(out), (min(xs), min(ys), max(xs), max(ys))

geoms = src["objects"]["counties"]["geometries"]
paths, bbox = {}, {}
for g in geoms:
    cid = NAME2ID[g["properties"]["COUNTYNAME"]]
    paths[cid], bbox[cid] = path_for(cid, g)

out = {
    "viewBox": [0, 0, 560, round(H)],
    "paths": paths,
    "bbox": {k: [round(v, 1) for v in b] for k, b in bbox.items()},
    "insets": [{"id": k, "box": [round(bbox[k][0] - 6), round(bbox[k][1] - 16), round(bbox[k][2] - bbox[k][0] + 12), round(bbox[k][3] - bbox[k][1] + 22)]} for k in INSET],
    "attribution": "taiwan-atlas（MIT），內政部國土測繪中心",
}
dst = ROOT / "site" / "geo"; dst.mkdir(exist_ok=True)
(dst / "taiwan.js").write_text("window.TW_GEO = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print("wrote", dst / "taiwan.js", (dst / "taiwan.js").stat().st_size // 1024, "KB; counties", len(paths))
