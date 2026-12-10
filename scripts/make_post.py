"""產生 Facebook 粉絲專頁「每日重點」貼文草稿 → data/outbox/fb_post.txt（不呼叫任何 AI API）。
內容只取自網站資料：模型勝率與前次比較、國會席次、2027 補選進度，加上依日期輪替的「今日看點」（政策議題／縣市焦點）。
用法：python -I scripts/make_post.py   （每日更新流程在 build.py 之後執行）
發文：GitHub → Actions →「Post to Facebook」→ Run workflow（人工確認後才發）。
"""
import json, pathlib, datetime, sys
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"
URL = "https://taiwan-indie-lab.github.io/taiwan-election-observatory/"
J = lambda n: json.loads((D / f"{n}.json").read_text(encoding="utf-8"))
fc, reg, pol = J("forecast"), J("forecast_registry"), J("policies")
cs = {c["id"]: c for c in J("counties")["counties"]}
today = datetime.date.today()

snaps = reg.get("snapshots", [])
cur = fc["overall_dpp_win_prob"]
prev = prev_date = None
for s in reversed(snaps):
    if s["date"] < today.isoformat():
        prev = s["forecasters"].get("Claude 模型", {}).get("p_dpp"); prev_date = s["date"]; break
chg = "" if prev is None else (f"（與 {prev_date[5:].replace('-', '/')} 登記值相同）" if abs(cur - prev) < 0.05 else f"（較 {prev_date[5:].replace('-', '/')} 登記值 {cur - prev:+.1f} 個百分點）")
L = fc.get("legislative", {})
S = L.get("seats", {})
lines = [f"📊 台灣選舉觀測站｜每日重點 {today:%m/%d}", "",
         f"🗳 2028 總統：模型估計賴清德連任機率 {cur:.1f}%{chg}"]
if S:
    lines.append(f"🏛 2028 立委：民進黨單獨過半機率 {int(L['prob']['dpp_majority'] + 0.5)}%，中位席次 綠 {S['DPP']['median']:.0f}・藍 {S['KMT']['median']:.0f}・白 {S['TPP']['median']:.0f}")
B = pol.get("byelection2027")
if B:
    t = B.get("timing", {}).get("text", "")
    date_txt = "投票日尚未公布" if "尚未" in t else t.split("。")[0]
    named = sum(1 for s in B["seats"] for c in s["candidates"] if c.get("status") in ("nominee", "declared"))
    lines.append(f"📍 2027 立委補選：{len(B['seats'])} 席出缺，{date_txt}；已正式提名或表態 {named} 人")

# 今日看點：奇數日＝政策議題、偶數日＝縣市焦點（依日期輪替，不重複太快）
lines += ["", "🔎 今日看點"]
doy = today.timetuple().tm_yday
issues = pol.get("issues", [])
if doy % 2 and issues:
    it = issues[(doy // 2) % len(issues)]
    lines.append(f"【{it['name']}】三黨立場")
    for k, n in (("DPP", "民進黨"), ("KMT", "國民黨"), ("TPP", "民眾黨")):
        pos = (it["parties"].get(k) or {}).get("position", "").split("；")[0].split("。")[0]
        if len(pos) > 80:  # 在逗號處截斷，不切在半句
            cut = pos.rfind("，", 0, 80)
            pos = pos[:cut if cut > 20 else 80] + "…"
        lines.append(f"・{n}：{pos}")
    lines.append("（完整立場與出處見網站「政策」章節）")
else:
    ids = sorted(pol.get("mayor_analysis", {}))
    if ids:
        cid = ids[(doy // 2) % len(ids)]
        c = cs[cid]; m = c["mayor2026"]
        lean = fc.get("county_pvi", {}).get(cid)
        tag = "" if lean is None else ("偏綠" if lean > 3 else "偏藍" if lean < -3 else "藍綠相近")
        lines.append(f"【{c['name']}】2026 縣市長 {m['winner']} {m['share']:.1f}% 對 {m['opp']} {m['opp_share']:.1f}%" + ("，政黨輪替" if m.get("flip") else ""))
        if tag: lines.append(f"2028 模型歸類：{tag}（傾向值 {lean:+.1f}）")
        lines.append("（各里得票、候選人政見見網站「地方版圖」「政策」章節）")
lines += ["", f"👉 {URL}", "", "※ 機率為模型推估，非民調；資料來源：中選會、內政部、政大選研中心等，網站均附出處。",
          "#2028總統大選 #立委選舉 #台灣選舉"]
out = D / "outbox" / "fb_post.txt"
out.parent.mkdir(exist_ok=True)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(out.read_text(encoding="utf-8"))
