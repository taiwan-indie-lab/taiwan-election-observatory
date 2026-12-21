"""每日勝率走勢：data/forecast_history.json 每天一筆（模型、Claude 判讀、第二意見 AI、國會過半、各訊號）。
由 scripts/build.py 自動呼叫（同一天重跑會覆寫當天那筆）；model.py 讀前一天那筆做「今天為什麼變」拆解。
補建過去紀錄（從 git 歷史的每日提交讀 forecast.json 與 ai_views.json）：python -I scripts/history.py --backfill
"""
import json, pathlib, subprocess, sys

SIG = ("fund", "poll", "appr", "local", "acad")


def entry(f, v):
    s = f.get("signals", {})
    L = f.get("legislative") or {}
    g = (v or {}).get("gemini") or {}
    return {
        "date": f["as_of"],
        "model_version": f.get("model_version"),
        "p_dpp": f["overall_dpp_win_prob"],
        "core": s.get("core_dpp_two_party"),
        "signals": {k: s[k] for k in SIG if k in s},
        "weights": {k: w for k, w in (s.get("weights") or {}).items() if k in SIG},
        "approval_avg": s.get("approval_avg"),
        "p_dpp_majority": (L.get("prob") or {}).get("dpp_majority"),
        "dpp_seats": ((L.get("seats") or {}).get("DPP") or {}).get("median"),
        "claude_judgment": ((v or {}).get("claude") or {}).get("probability_dpp"),
        "second_ai": {"p": g.get("probability_dpp"), "model": g.get("model")} if g.get("probability_dpp") is not None else None,
    }


def _save(p, entries):
    entries = sorted({e["date"]: e for e in entries}.values(), key=lambda e: e["date"])
    doc = {"_note": __doc__.strip().splitlines()[0], "entries": entries}
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return doc


def update(D):
    D = pathlib.Path(D)
    p = D / "forecast_history.json"
    f = json.loads((D / "forecast.json").read_text(encoding="utf-8"))
    v = json.loads((D / "ai_views.json").read_text(encoding="utf-8")) if (D / "ai_views.json").exists() else None
    old = json.loads(p.read_text(encoding="utf-8"))["entries"] if p.exists() else []
    return _save(p, [e for e in old if e["date"] != f["as_of"]] + [entry(f, v)])


def backfill(root):
    root = pathlib.Path(root)
    git = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, encoding="utf-8").stdout
    commits = git("log", "--format=%H", "--reverse", "--", "data/forecast.json").split()
    by_date = {}
    for c in commits:  # 同一天多次提交 → 取當天最後一次
        try:
            f = json.loads(git("show", f"{c}:data/forecast.json"))
        except ValueError:
            continue
        if "as_of" not in f or "overall_dpp_win_prob" not in f:
            continue
        try:
            v = json.loads(git("show", f"{c}:data/ai_views.json"))
        except ValueError:
            v = None
        by_date[f["as_of"]] = entry(f, v)
    p = root / "data" / "forecast_history.json"
    old = json.loads(p.read_text(encoding="utf-8"))["entries"] if p.exists() else []
    keep = {e["date"]: e for e in old}
    keep.update({d: e for d, e in by_date.items() if d not in keep})
    # git 裡沒有當天 forecast.json 的日子（早期模型沒寫 as_of），用預測登記簿補勝率（沒有各訊號明細）
    rp = root / "data" / "forecast_registry.json"
    for s in (json.loads(rp.read_text(encoding="utf-8")).get("snapshots", []) if rp.exists() else []):
        if s["date"] in keep:
            continue
        fc = s["forecasters"]
        m, g = fc.get("Claude 模型", {}), fc.get("Gemini", {})
        keep[s["date"]] = {"date": s["date"], "model_version": s.get("model_version"), "p_dpp": m.get("p_dpp"), "core": m.get("dpp_two_party"),
                           "signals": {}, "weights": {}, "approval_avg": None, "p_dpp_majority": m.get("p_dpp_majority"), "dpp_seats": m.get("dpp_seats"),
                           "claude_judgment": fc.get("Claude 判讀", {}).get("p_dpp"),
                           "second_ai": {"p": g["p_dpp"], "model": g.get("model")} if g.get("p_dpp") is not None else None, "source": "forecast_registry"}
    return _save(p, list(keep.values()))


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    root = pathlib.Path(__file__).resolve().parent.parent
    if "--backfill" in sys.argv:
        d = backfill(root)
    else:
        d = update(root / "data")
    print(len(d["entries"]), "entries:", ", ".join(f'{e["date"]} {e["p_dpp"]}' for e in d["entries"][-10:]))
