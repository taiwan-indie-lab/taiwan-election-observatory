"""預測登記簿：把 Claude 模型、Claude 判讀、Gemini 對 2028 的預測定期留存（git 會保存時間戳，事後不能改），
開票後與所有民調機構用同一套標準評分：
  - 總統勝負：Brier 分數 =（預測的賴清德勝率 − 實際結果[勝=1/敗=0]）²，越低越好；另記是否猜中
  - 得票：綠營二黨得票中位數 vs 實際的誤差（百分點）
  - 立委：民進黨席次中位數 vs 實際席次的誤差
規則：距上次登記 ≥ 7 天，或任一預測勝率變動 ≥ 2 個百分點，就新增一筆。由 scripts/build.py 自動呼叫。
"""
import json, datetime, pathlib

def update(D):
    D = pathlib.Path(D)
    f = json.loads((D / "forecast.json").read_text(encoding="utf-8"))
    v = json.loads((D / "ai_views.json").read_text(encoding="utf-8"))
    p = D / "forecast_registry.json"
    reg = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {
        "_note": __doc__, "target": "2028 中華民國總統副總統及立法委員選舉", "result": None, "snapshots": []}
    L = f.get("legislative") or {}
    snap = {"date": datetime.date.today().isoformat(), "model_version": f.get("model_version"),
            "forecasters": {
                "Claude 模型": {"p_dpp": f["overall_dpp_win_prob"], "dpp_two_party": f["signals"]["core_dpp_two_party"],
                                "dpp_seats": (L.get("seats") or {}).get("DPP", {}).get("median"), "p_dpp_majority": (L.get("prob") or {}).get("dpp_majority")},
                "Claude 判讀": {"p_dpp": v["claude"].get("probability_dpp")},
                "Gemini": {"p_dpp": v["gemini"].get("probability_dpp"), "model": v["gemini"].get("model")},
            }}
    BY = f.get("byelection2027") or {}
    if BY.get("seats"):  # 2027-03-13 補選各選區綠營勝率也一起留存，開票後回測
        snap["byelection2027"] = {r["key"]: r.get("dpp_win_prob") for r in BY["seats"]}
    last = reg["snapshots"][-1] if reg["snapshots"] else None
    def changed():
        if not last: return True
        days = (datetime.date.fromisoformat(snap["date"]) - datetime.date.fromisoformat(last["date"])).days
        if days >= 7: return True
        for k, x in snap["forecasters"].items():
            a, b = x.get("p_dpp"), last["forecasters"].get(k, {}).get("p_dpp")
            if a is not None and b is not None and abs(a - b) >= 2: return True
        return False
    if changed():
        if last and last["date"] == snap["date"]:
            reg["snapshots"][-1] = snap
        else:
            reg["snapshots"].append(snap)
        p.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
    return reg
