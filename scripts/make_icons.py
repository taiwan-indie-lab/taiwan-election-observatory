"""產生 App 圖示（site/icons/）：深色底＋台灣本島輪廓（取自 site/geo/taiwan.js）＋綠藍兩色條。
用法：python -I scripts/make_icons.py
"""
import json, re, pathlib
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
geo = json.loads((ROOT / "site/geo/taiwan.js").read_text(encoding="utf-8").split("=", 1)[1].rstrip(";\n"))
polys = []
for cid, d in geo["paths"].items():
    if cid in ("KIN", "LIE", "PEN"):
        continue
    for seg in re.findall(r"M([^Z]+)Z", d):
        pts = [tuple(map(float, p.split(","))) for p in seg.split("L")]
        if len(pts) > 20:
            polys.append(pts)
xs = [x for p in polys for x, _ in p]; ys = [y for p in polys for _, y in p]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

def icon(size, pad, rounded=True):
    S = size * 4  # 超取樣
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    bg = (24, 26, 30, 255)
    if rounded:
        dr.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=bg)
    else:
        dr.rectangle([0, 0, S, S], fill=bg)
    k = (S * (1 - 2 * pad)) / max(x1 - x0, y1 - y0)
    ox = (S - (x1 - x0) * k) / 2; oy = (S - (y1 - y0) * k) / 2 - S * 0.03
    for p in polys:
        dr.polygon([((x - x0) * k + ox, (y - y0) * k + oy) for x, y in p], fill=(242, 240, 235, 255))
    bw, bh, by = S * 0.16, S * 0.035, S * (1 - pad * 0.62)
    dr.rounded_rectangle([S / 2 - bw - S * 0.01, by, S / 2 - S * 0.01, by + bh], radius=bh / 2, fill=(46, 139, 46, 255))
    dr.rounded_rectangle([S / 2 + S * 0.01, by, S / 2 + bw + S * 0.01, by + bh], radius=bh / 2, fill=(74, 116, 230, 255))
    return im.resize((size, size), Image.LANCZOS)

out = ROOT / "site/icons"; out.mkdir(exist_ok=True)
icon(192, 0.16).save(out / "icon-192.png")
icon(512, 0.16).save(out / "icon-512.png")
icon(512, 0.24, rounded=False).save(out / "icon-maskable-512.png")
icon(180, 0.16, rounded=False).save(out / "apple-touch-icon.png")
icon(32, 0.12).save(out / "favicon-32.png")
print("icons written to", out)
