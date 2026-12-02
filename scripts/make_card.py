"""每日分享圖卡 → site/og.png（1200×630；網站分享預覽與 Facebook 圖片貼文共用）。
只用網站資料，不呼叫 AI API。需要 Pillow 與中文字型（Windows 微軟正黑體或 Noto Sans TC）；找不到字型時略過。
用法：python -I scripts/make_card.py（build.py 會呼叫）"""
import json, pathlib, datetime

FONTS = [("C:/Windows/Fonts/msjhbd.ttc", "C:/Windows/Fonts/msjh.ttc"),
         ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")]
BG, INK, MUTED, LINE = (246, 245, 241), (29, 29, 31), (107, 107, 112), (227, 225, 218)
DPP, KMT, TPP = (46, 139, 46), (37, 71, 168), (27, 163, 198)


def build(D, SITE):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    fb = next(((b, r) for b, r in FONTS if pathlib.Path(b).exists() and pathlib.Path(r).exists()), None)
    if not fb:
        return None
    F = lambda s, bold=False: ImageFont.truetype(fb[0] if bold else fb[1], s)
    fc = json.loads((D / "forecast.json").read_text(encoding="utf-8"))
    L = fc.get("legislative", {}); S = L.get("seats", {})
    p = fc["overall_dpp_win_prob"]
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 10], fill=(180, 87, 43))
    d.text((60, 48), "台灣選舉觀測站", font=F(40, True), fill=INK)
    d.text((W - 60, 58), f"每日更新　{datetime.date.today():%Y/%m/%d}", font=F(28), fill=MUTED, anchor="ra")
    # 總統
    d.text((60, 140), "2028 總統：賴清德連任機率", font=F(34), fill=MUTED)
    d.text((60, 186), f"{int(p + 0.5)}%", font=F(150, True), fill=DPP if p >= 50 else KMT)
    bx, by, bw = 60, 380, 500
    d.rounded_rectangle([bx, by, bx + bw, by + 26], 13, fill=KMT)
    d.rounded_rectangle([bx, by, bx + max(26, int(bw * p / 100)), by + 26], 13, fill=DPP)
    d.text((bx, by + 40), "綠 連任", font=F(26), fill=DPP); d.text((bx + bw, by + 40), "在野 勝選", font=F(26), fill=KMT, anchor="ra")
    # 立委
    x0 = 660
    d.line([(x0 - 40, 140), (x0 - 40, 470)], fill=LINE, width=3)
    d.text((x0, 140), "2028 立委（113 席）預估中位數", font=F(34), fill=MUTED)
    y = 200
    for k, nm, col in (("DPP", "民進黨", DPP), ("KMT", "國民黨", KMT), ("TPP", "民眾黨", TPP)):
        if k not in S: continue
        v = S[k]["median"]
        d.text((x0, y), nm, font=F(36, True), fill=col)
        d.rounded_rectangle([x0 + 150, y + 10, x0 + 150 + int(300 * v / 70), y + 38], 8, fill=col)
        d.text((x0 + 160 + int(300 * v / 70), y + 2), f"{v:.0f}", font=F(40, True), fill=INK)
        y += 72
    if L.get("prob"):
        d.text((x0, y + 10), f"民進黨單獨過半機率 {int(L['prob']['dpp_majority'] + 0.5)}%", font=F(30), fill=INK)
    d.line([(60, 520), (W - 60, 520)], fill=LINE, width=2)
    d.text((60, 545), "taiwan-indie-lab.github.io/taiwan-election-observatory", font=F(28), fill=INK)
    d.text((W - 60, 548), "模型推估，非民調・附資料出處", font=F(24), fill=MUTED, anchor="ra")
    out = SITE / "og.png"
    im.save(out, optimize=True)
    return out


if __name__ == "__main__":
    R = pathlib.Path(__file__).resolve().parent.parent
    print(build(R / "data", R / "site"))
