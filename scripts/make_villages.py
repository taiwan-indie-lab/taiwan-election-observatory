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
garcs = {}
for g in topo["objects"]["villages"]["geometries"]:
    p = g["properties"]
    if p["TOWNNAME"] == "烏坵鄉" or not p.get("VILLNAME"):
        continue
    by[CID[N(p["COUNTYNAME"])]].append((N(p["TOWNNAME"]), N(p["VILLNAME"]), list(rings(g))))
    garcs.setdefault(CID[N(p["COUNTYNAME"])], []).append((N(p["TOWNNAME"]), N(p["VILLNAME"]), g))
RD = {}
_rd = ROOT / "data/rep_district_villages.json"
if _rd.exists():
    RD = json.load(open(_rd, encoding="utf-8"))["county"]
SKIP_RD = {("CHA", "田尾鄉"), ("PIF", "南州鄉"), ("TTT", "金峰鄉")}  # 2022→2026 代表選區數改變，邊界可能不同

def ring_arcs(g):
    polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]] if g["type"] == "Polygon" else []
    return [ring for poly in polys for ring in poly]

def rep_outlines(cid, town, proj):
    """把同一鄉鎮內同一代表選區的村里合併，回傳 {選區號: path}。"""
    rd = RD.get(cid, {}).get(town)
    if not rd or (cid, town) in SKIP_RD:
        return None, None
    items = [(v, g) for (t_, v, g) in garcs[cid] if t_ == town]
    look = lambda v: rd.get(v) or rd.get(v.replace("[", "").replace("]", ""))
    owner = {}
    for v, g in items:
        for ring in ring_arcs(g):
            for a in ring:
                owner.setdefault(a if a >= 0 else ~a, []).append(look(v))
    segs = collections.defaultdict(list)
    for v, g in items:
        d = look(v)
        if d is None:
            continue
        for ring in ring_arcs(g):
            for a in ring:
                if owner[a if a >= 0 else ~a].count(d) == 1:
                    segs[d].append(arcs[a] if a >= 0 else arcs[~a][::-1])
    out = {}
    for d, ss in segs.items():
        start = collections.defaultdict(list)
        for s in ss:
            start[s[0]].append(s)
        used, parts = set(), []
        for s in ss:
            if id(s) in used:
                continue
            ring = list(s); used.add(id(s))
            while ring[-1] != ring[0]:
                nxt = next((c for c in start.get(ring[-1], []) if id(c) not in used), None)
                if nxt is None:
                    break
                used.add(id(nxt)); ring.extend(nxt[1:])
            pts = [proj(lo, la) for lo, la in ring]
            simp = [pts[0]]
            for q in pts[1:]:
                if abs(q[0] - simp[-1][0]) + abs(q[1] - simp[-1][1]) > 0.6:
                    simp.append(q)
            if len(simp) >= 3:
                parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in simp) + "Z")
        out[str(d)] = "".join(parts)
    vmap = {v: look(v) for v, _ in items}
    return out, vmap

VV = {}
_vv = ROOT / "data/village_votes.json"
if _vv.exists():
    VV = json.load(open(_vv, encoding="utf-8"))["county"]
V24 = {}
_v24 = ROOT / "data/village_2024.json"
if _v24.exists():
    V24 = json.load(open(_v24, encoding="utf-8"))["county"]
PLV = {}
_plv = ROOT / "data/partylist_village_2024.json"
if _plv.exists():
    PLV = json.load(open(_plv, encoding="utf-8"))["county"]
VC = {}
_vc = ROOT / "data/village_chiefs.json"
if _vc.exists():
    VC = json.load(open(_vc, encoding="utf-8"))["county"]
    import unicodedata
    _nm = lambda x: unicodedata.normalize("NFC", x).replace("󻕯", "塭")  # 中選會相容字／造字
    VC = {c: {t: {_nm(v): r for v, r in vs.items()} for t, vs in ts.items()} for c, ts in VC.items()}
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
        v24 = V24.get(cid, {}).get(town, {})
        if v24:
            T["v24"] = {}
            for v in T["v"]:
                r = v24.get(v) or v24.get(v.replace("[", "").replace("]", ""))
                if r:
                    T["v24"][v] = {"leg": r.get("leg"), "L": r.get("L", [])[:4], "P": r.get("P", {})}
        pl = PLV.get(cid, {}).get(town)
        if pl:
            T["pl"] = {v: pl[v] for v in T["v"] if v in pl}
        vv = VV.get(cid, {}).get(town)
        if vv:
            T["vv"] = {v: vv[v] for v in T["v"] if v in vv}
        rp, vmap = rep_outlines(cid, town, lambda lo, la: ((lo - min(lons)) * cl * k, (max(lats) - la) * k))
        if rp:
            T["rp"], T["rd"] = rp, {v: n for v, n in vmap.items() if n}
        unmatched.extend(f"{town}{v}" for v in T["v"] if not T["r"][v])
    f = dst / f"{cid}.js"
    f.write_text(f"(window.TW_VILL=window.TW_VILL||{{}})[{json.dumps(cid)}]=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    total += f.stat().st_size
print("wrote", len(by), "files,", total // 1024, "KB total; villages without result:", len(unmatched), unmatched)
