"""把國土測繪中心「村里界圖(TWD97經緯度)」Shapefile 轉成 TopoJSON（與 taiwan-atlas villages 相同結構），供 make_villages.py 使用。
相鄰村里共用同一段邊界（arc），簡化時兩邊一致，代表選區外框也能正確合併。只用 Python 標準庫。
用法：python -I scripts/shp_to_topo.py <輸出.json> <村里界.shp> [<其他.shp> ...]
來源：https://data.gov.tw/dataset/7438（內政部國土測繪中心，政府資料開放授權）"""
import json, struct, sys, pathlib, collections

Q = 1e5        # 座標量化：1e-5 度（約 1 公尺）
TOL = 8        # 簡化容許誤差（量化單位，約 8 公尺）


def read_dbf(p):
    f = p.read_bytes(); n, hl, rl = struct.unpack("<IHH", f[4:12])
    flds, o = [], 32
    while f[o] != 0x0D:
        flds.append((f[o:o + 11].split(b"\0")[0].decode(), f[o + 16])); o += 32
    out = []
    for r in range(n):
        rec = f[hl + r * rl + 1:hl + (r + 1) * rl]; q = 0; d = {}
        for nm, ln in flds:
            d[nm] = rec[q:q + ln].decode("utf-8", "replace").strip(); q += ln
        out.append(d)
    return out


def read_shp(p):
    f = p.read_bytes(); o = 100; shapes = []
    while o < len(f):
        _, ln = struct.unpack(">ii", f[o:o + 8]); body = f[o + 8:o + 8 + ln * 2]; o += 8 + ln * 2
        st = struct.unpack("<i", body[:4])[0]
        if st == 0:
            shapes.append([]); continue
        assert st in (5, 15, 25), st
        np_, npt = struct.unpack("<ii", body[36:44])
        parts = list(struct.unpack(f"<{np_}i", body[44:44 + 4 * np_])) + [npt]
        pts = struct.unpack(f"<{2 * npt}d", body[44 + 4 * np_:44 + 4 * np_ + 16 * npt])
        rings = []
        for a, b in zip(parts, parts[1:]):
            ring = []
            for i in range(a, b):
                q = (round(pts[2 * i] * Q), round(pts[2 * i + 1] * Q))
                if not ring or ring[-1] != q:
                    ring.append(q)
            if len(ring) >= 4:
                if ring[0] != ring[-1]: ring.append(ring[0])
                rings.append(ring)
        shapes.append(rings)
    return shapes


def dp(pts):
    """Douglas–Peucker，保留兩端點。"""
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts) - 1)]
    while st:
        a, b = st.pop(); (x1, y1), (x2, y2) = pts[a], pts[b]; dx, dy = x2 - x1, y2 - y1; L = (dx * dx + dy * dy) ** .5
        best, bi = -1, -1
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * (x - x1) - dx * (y - y1)) / L if L else ((x - x1) ** 2 + (y - y1) ** 2) ** .5
            if d > best: best, bi = d, i
        if best > TOL:
            keep[bi] = True; st += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def main(out, shps):
    feats = []
    for s in shps:
        s = pathlib.Path(s)
        for props, rings in zip(read_dbf(s.with_suffix(".dbf")), read_shp(s)):
            if rings: feats.append((props, rings))
    # 交點：鄰點集合不等於 2 的點
    nb = collections.defaultdict(set)
    for _, rings in feats:
        for r in rings:
            for i in range(len(r) - 1):
                nb[r[i]].add(r[i + 1]); nb[r[i + 1]].add(r[i])
    junc = {p for p, s in nb.items() if len(s) != 2}
    arcs, index = [], {}

    def arc_id(seg):
        k = tuple(seg)
        if k in index: return index[k]
        rk = tuple(reversed(seg))
        if rk in index: return ~index[rk]
        index[k] = len(arcs); arcs.append(seg); return index[k]

    geoms = []
    for props, rings in feats:
        rr = []
        for r in rings:
            body = r[:-1]
            js = [i for i, p in enumerate(body) if p in junc]
            if not js:  # 獨立環（島嶼、被包圍的村里）：以最小點為起點，正反向可共用
                m = body.index(min(body)); body = body[m:] + body[:m]
                rr.append([arc_id(body + [body[0]])]); continue
            body = body[js[0]:] + body[:js[0]]; ring = body + [body[0]]
            cuts = [i for i, p in enumerate(ring) if p in junc]
            rr.append([arc_id(ring[a:b + 1]) for a, b in zip(cuts, cuts[1:])])
        geoms.append({"type": "Polygon", "arcs": rr,
                      "properties": {"COUNTYNAME": props.get("COUNTYNAME", ""), "TOWNNAME": props.get("TOWNNAME", ""), "VILLNAME": props.get("VILLNAME", ""), "VILLCODE": props.get("VILLCODE", "")}})
    x0 = min(p[0] for a in arcs for p in a); y0 = min(p[1] for a in arcs for p in a)
    enc = []
    for a in arcs:
        a = dp(a); px, py = x0, y0; e = []
        for x, y in a:
            e.append([x - px, y - py]); px, py = x, y
        e[0] = [a[0][0] - x0, a[0][1] - y0]
        enc.append(e)
    topo = {"type": "Topology", "transform": {"scale": [1 / Q, 1 / Q], "translate": [x0 / Q, y0 / Q]},
            "objects": {"villages": {"type": "GeometryCollection", "geometries": geoms}}, "arcs": enc}
    pathlib.Path(out).write_text(json.dumps(topo, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("features", len(geoms), "arcs", len(arcs), "points", sum(len(a) for a in enc), "->", out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1], sys.argv[2:])
