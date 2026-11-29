"""把 data/*.json 打包成 site/data.js（讓網站可直接以 file:// 或任何靜態主機開啟）。
執行：python -I scripts/build.py
"""
import json, pathlib, datetime
import sys
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"
bundle = {}
for name in ("counties", "polls", "scenarios", "forecast", "ai_views", "sources", "schedule", "pollster_track", "demographics"):
    p = D / f"{name}.json"
    bundle[name] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
bundle["built"] = datetime.datetime.now().isoformat(timespec="minutes")
out = ROOT / "site" / "data.js"
out.write_text("window.DATA = " + json.dumps(bundle, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"wrote {out} ({out.stat().st_size // 1024} KB)")
