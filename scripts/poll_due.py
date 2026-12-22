"""定期民調逾期提醒：依 data/poll_calendar.json 的發布週期，檢查 polls.json／academic.json 最近一次收錄的日期，
算出下次預計日期與是否逾期，寫回 poll_calendar.json 的 status。由 scripts/build.py 自動呼叫；逾期項目會印出，每日任務寫進日誌待辦。
"""
import json, pathlib, datetime


def _today():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=8)).date()


def update(D, today=None):
    D = pathlib.Path(D)
    p = D / "poll_calendar.json"
    if not p.exists():
        return None
    cal = json.loads(p.read_text(encoding="utf-8"))
    polls = json.loads((D / "polls.json").read_text(encoding="utf-8"))
    today = today or _today()
    out = []
    for s in cal["series"]:
        row = {"name": s["name"], "habit": s.get("habit", "")}
        if s.get("kind") == "nccu":
            ac = json.loads((D / "academic.json").read_text(encoding="utf-8")) if (D / "academic.json").exists() else {}
            last = str((ac.get("nccu", {}).get("years") or [""])[-1])
            row["last"] = last
            if last.endswith(".06"):   # 上半年資料 → 下次是隔年 1 月的全年版
                due = datetime.date(int(last[:4]) + 1, 1, 31)
            elif last[:4].isdigit():   # 全年資料 → 下次是隔年 7 月的上半年版
                due = datetime.date(int(last[:4]) + 1, 7, 31)
            else:
                due = None
        else:
            dates = sorted(x["field_end"] for k in s.get("lists", ["approval"]) for x in polls.get(k, []) if s["match"] in x.get("pollster", ""))
            row["last"] = dates[-1] if dates else None
            known = s.get("last_published_known")
            # 資料庫沒有收錄，但知道機構最近一次發布日：用它推算，並分清楚是「機構久未發布」還是「我們漏收」
            base = dates[-1] if dates else known
            due = (datetime.date.fromisoformat(base) + datetime.timedelta(days=s["every_days"] + s.get("grace_days", 0))) if base else None
            if not dates and known:
                row["last_published_known"] = known
                row["note"] = f"機構官網最新一期 {known}，之後未見發布" + (f"（{s['source_check']}）" if s.get("source_check") else "")
        row["due"] = due.isoformat() if due else None
        row["overdue"] = bool(due and today > due) or row["last"] is None
        if row["last"] is None and "note" not in row:
            row["note"] = "資料庫尚無此系列"
        out.append(row)
    cal["status"] = {"as_of": today.isoformat(), "items": out}
    p.write_text(json.dumps(cal, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for r in out:
        if r["overdue"]:
            print(f"[民調逾期] {r['name']}：最近收錄 {r['last'] or '無'}，預計 {r['due'] or '—'} 前應有新資料（{r['habit']}）" + (f"；{r['note']}" if r.get("note") else ""))
    return cal


if __name__ == "__main__":
    import sys
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    update(pathlib.Path(__file__).resolve().parent.parent / "data")
