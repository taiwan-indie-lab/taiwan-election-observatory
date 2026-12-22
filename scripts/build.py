"""把 data/*.json 打包成 site/data.js（讓網站可直接以 file:// 或任何靜態主機開啟）。
執行：python -I scripts/build.py
"""
import json, pathlib, datetime, importlib.util
import sys
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"
# 先更新預測登記簿
_spec = importlib.util.spec_from_file_location("registry", pathlib.Path(__file__).with_name("registry.py"))
_reg = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_reg); _reg.update(ROOT / "data")
# 每日勝率走勢（data/forecast_history.json，同一天覆寫）
_hs = importlib.util.spec_from_file_location("history", pathlib.Path(__file__).with_name("history.py"))
_hist = importlib.util.module_from_spec(_hs); _hs.loader.exec_module(_hist); _hist.update(ROOT / "data")
# 定期民調逾期提醒（data/poll_calendar.json → 寫入 poll_due 欄位）
_ps = importlib.util.spec_from_file_location("poll_due", pathlib.Path(__file__).with_name("poll_due.py"))
_pdue = importlib.util.module_from_spec(_ps); _ps.loader.exec_module(_pdue); _pdue.update(ROOT / "data")
# 政策：由資料重算 AI 分析文字
_sp = importlib.util.spec_from_file_location("policy_analysis", pathlib.Path(__file__).with_name("policy_analysis.py"))
_pa = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_pa); _pa.build(ROOT / "data")
def _mod(n):
    sp = importlib.util.spec_from_file_location(n, pathlib.Path(__file__).with_name(f"{n}.py")); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
# 回測、開放資料 CSV、各縣市靜態頁／英文摘要／sitemap、每日分享圖卡
_mod("backtest").build(ROOT / "data")
_mod("export_csv").build(ROOT / "data", ROOT / "site")
_mod("make_pages").build(ROOT / "data", ROOT / "site")
print("share card:", _mod("make_card").build(ROOT / "data", ROOT / "site"))
bundle = {}
for name in ("counties", "polls", "scenarios", "forecast", "ai_views", "sources", "schedule", "pollster_track", "demographics", "candidates", "forecast_registry", "academic", "districts", "changelog", "legis_composition", "legislative", "council_districts", "indigenous_2024", "partylist_2024", "policies", "legis_2026mayor", "backtest", "opendata", "support", "forecast_history", "poll_calendar"):
    p = D / f"{name}.json"
    bundle[name] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
bundle["built"] = datetime.datetime.now().isoformat(timespec="minutes")
# 點選後才需要的大型資料另存 data-detail.js（首頁先顯示，背景再載入）
DETAIL = ("districts", "council_districts", "indigenous_2024", "partylist_2024", "policies")
detail = {k: bundle.pop(k) for k in DETAIL}
out = ROOT / "site" / "data.js"
out.write_text("window.DATA = " + json.dumps(bundle, ensure_ascii=False) + ";\n", encoding="utf-8")
out2 = ROOT / "site" / "data-detail.js"
out2.write_text("window.DATA_DETAIL = " + json.dumps(detail, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"wrote {out} ({out.stat().st_size // 1024} KB) + {out2.name} ({out2.stat().st_size // 1024} KB)")

# 快取破壞：index.html 引用的 css/js 加上版本號，部署後訪客會立刻載入新版
import re
ver = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
for idx in (ROOT / "site" / "index.html", ROOT / "site" / "guide.html"):
    if not idx.exists():
        continue
    html = idx.read_text(encoding="utf-8")
    html = re.sub(r'(src|href)="((?:geo/)?[\w.-]+\.(?:js|css))(?:\?v=\d+)?"', lambda m: f'{m.group(1)}="{m.group(2)}?v={ver}"', html)
    idx.write_text(html, encoding="utf-8")
