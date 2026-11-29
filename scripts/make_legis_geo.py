"""立委選區地圖：依中選會「第11屆立法委員選舉選舉區範圍」CSV，把 taiwan-atlas 村里圖合併成 73 個選區（site/geo/legis.js）。
用法：python -I scripts/make_legis_geo.py <villages-10t.json> <立法委員選舉區範圍.csv>
做法：每個村里歸到所屬選區；只保留「兩側屬於不同選區（或海岸）」的邊界弧線，再接成封閉環。
投影與全國地圖（make_geo.py）相同，網站點縣市時以 viewBox 放大。
村里名稱若與 CSV 對不上（村里整併、異體字），依相鄰村里多數決歸區，數量會印出。
"""
import json, math, sys, csv, re, pathlib, collections
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
topo = json.load(open(sys.argv[1], encoding="utf-8"))
rows = list(csv.reader(open(sys.argv[2], encoding="utf-8-sig")))[1:]
N = lambda s: s.replace("台", "臺").replace(" ", "").replace("　", "").strip()
CID = {N(c["name"]): c["id"] for c in json.load(open(ROOT / "data/counties.json", encoding="utf-8"))["counties"]}

# ---- 解析選區範圍 ----
whole, vill, wcounty = {}, {}, {}
for name, rng in rows:
    m = re.match(r"(.+?[縣市])第(\d+)選舉區", N(name))
    if m:
        county, no = m.group(1), int(m.group(2))
    else:  # 單一選區縣市（例：澎湖縣選舉區）
        county, no = re.match(r"(.+?[縣市])", N(name)).group(1), 1
    key = f"{CID[county]}-{no}"
    town = None
    if N(rng) == county:
        wcounty[county] = key; continue
    for tok in N(rng).split("、"):
        tok = re.sub(r"等\d+[里村]$", "", tok.strip())
        if "－" in tok:
            town, v = tok.split("－", 1)
            vill[(county, town, v)] = key
        elif town and re.search(r"[里村]$", tok) and not re.search(r"[區鄉鎮市]$", tok):
            vill[(county, town, tok)] = key
        elif tok:
            town = None
            whole[(county, tok)] = key
print("districts", len({*whole.values(), *vill.values(), *wcounty.values()}), "whole towns", len(whole), "listed villages", len(vill))

# ---- 村里歸區 ----
geoms = topo["objects"]["villages"]["geometries"]
assign, unmatched = [], []
for i, g in enumerate(geoms):
    p = g["properties"]
    c, t, v = N(p["COUNTYNAME"]), N(p["TOWNNAME"]), N(p.get("VILLNAME") or "")
    if t == "烏坵鄉":
        assign.append(None); continue
    k = wcounty.get(c) or whole.get((c, t)) or vill.get((c, t, v))
    assign.append(k)
    if k is None:
        unmatched.append(i)

def garcs(g):
    polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]] if g["type"] == "Polygon" else []
    return [ring for poly in polys for ring in poly]

users = collections.defaultdict(list)
for i, g in enumerate(geoms):
    for ring in garcs(g):
        for a in ring:
            users[a if a >= 0 else ~a].append(i)
print("villages by name match:", len(geoms) - len(unmatched), "need neighbour fill:", len(unmatched), [geoms[i]["properties"]["TOWNNAME"] + geoms[i]["properties"]["VILLNAME"] for i in unmatched][:15])
# 未對上的村里：用相鄰（共用弧線）且已歸區的村里多數決，重複數輪
for _ in range(6):
    left = []
    for i in unmatched:
        cnt = collections.Counter()
        for ring in garcs(geoms[i]):
            for a in ring:
                for j in users[a if a >= 0 else ~a]:
                    if j != i and assign[j] and geoms[j]["properties"]["TOWNNAME"] == geoms[i]["properties"]["TOWNNAME"]:
                        cnt[assign[j]] += 1
        if cnt:
            assign[i] = cnt.most_common(1)[0][0]
        else:
            left.append(i)
    unmatched = left
print("unresolved villages", len(unmatched), [geoms[i]["properties"]["TOWNNAME"] + (geoms[i]["properties"].get("VILLNAME") or "") for i in unmatched][:10])

# ---- 弧線解碼（量化整數座標，端點可精確比對） ----
q = []
for a in topo["arcs"]:
    x = y = 0; pts = []
    for dx, dy in a:
        x += dx; y += dy; pts.append((x, y))
    q.append(pts)
sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]

def arc(a):
    return q[a] if a >= 0 else q[~a][::-1]

dist_rings = collections.defaultdict(list)
for key in set(k for k in assign if k):
    segs = []
    for i, g in enumerate(geoms):
        if assign[i] != key:
            continue
        for ring in garcs(g):
            for a in ring:
                own = [assign[j] for j in users[a if a >= 0 else ~a]]
                if own.count(key) == 1:  # 另一側是別的選區或海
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
        dist_rings[key].append(ring)

# ---- 投影（與 make_geo.py 相同） ----
COSLAT = math.cos(math.radians(23.7))
K = 560 / ((122.1 - 119.3) * COSLAT)
MAIN = (119.3, 25.35, K, 0, 0)
INSET = {"KIN": (118.18, 24.53, K * 1.4, 14, 46), "LIE": (119.88, 26.42, K * 1.1, 14, 150)}
H = (25.35 - 21.85) * K

out, label, bbox = {}, {}, {}
for key, rings in sorted(dist_rings.items()):
    box = INSET.get(key.split("-")[0], MAIN)
    parts, best, xs, ys = [], (0, 0, 0), [], []
    for r in rings:
        pts = []
        for X, Y in r:
            lon, lat = X * sx + tx, Y * sy + ty
            pts.append(((lon - box[0]) * COSLAT * box[2] + box[3], (box[1] - lat) * box[2] + box[4]))
        simp = [pts[0]]
        for p in pts[1:]:
            if abs(p[0] - simp[-1][0]) + abs(p[1] - simp[-1][1]) > 0.35:
                simp.append(p)
        if len(simp) < 3:
            continue
        a = abs(sum(simp[i][0] * simp[i - 1][1] - simp[i - 1][0] * simp[i][1] for i in range(len(simp)))) / 2
        if a < 0.02:
            continue
        parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in simp) + "Z")
        xs += [p[0] for p in simp]; ys += [p[1] for p in simp]
        if a > best[0]:
            # 標籤點：最大環的面積重心
            A = cx = cy = 0
            for i in range(len(simp)):
                x0, y0 = simp[i - 1]; x1, y1 = simp[i]; cr = x0 * y1 - x1 * y0
                A += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr
            best = (a, cx / (3 * A), cy / (3 * A)) if A else (a, simp[0][0], simp[0][1])
    out[key] = "".join(parts)
    label[key] = [round(best[1], 1), round(best[2], 1)]
    bbox[key] = [round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1)]

dst = ROOT / "site/geo/legis.js"
dst.write_text("window.TW_LEGIS = " + json.dumps({"viewBox": [0, 0, 560, round(H)], "paths": out, "label": label, "bbox": bbox,
              "source": "中選會 第11屆立法委員選舉選舉區範圍；taiwan-atlas（MIT）村里圖"}, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
print("wrote", dst, dst.stat().st_size // 1024, "KB; districts", len(out))

# ---- 選區組成（給網站：各選區含哪些鄉鎮市區、各鄉鎮市區屬哪些選區） ----
comp = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
for i, g in enumerate(geoms):
    k = assign[i]
    if not k:
        continue
    p = g["properties"]; t = N(p["TOWNNAME"])
    comp[k][t][0] += 1
tot_town = collections.Counter((N(g["properties"]["COUNTYNAME"]), N(g["properties"]["TOWNNAME"])) for g in geoms)
legis_comp = {}
for k, towns in comp.items():
    cty = [c for c, v in CID.items() if v == k.split("-")[0]][0]
    legis_comp[k] = [{"town": t, "villages": n, "whole": n == tot_town[(cty, t)]} for t, (n, _) in towns.items()]
(ROOT / "data/legis_composition.json").write_text(json.dumps({"_note": "各立委選區包含的鄉鎮市區（whole=false 表示只含部分村里）；中選會第11屆選舉區範圍。", "districts": legis_comp}, ensure_ascii=False, indent=0), encoding="utf-8")
print("composition written")
