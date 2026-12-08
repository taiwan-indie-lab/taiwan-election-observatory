"""
Gemini 端：搜集 + 獨立判讀
---------------------------------
用 Gemini API 的 Google Search grounding 搜尋「上次更新之後」的新民調、新聞與分析，
輸出結構化 JSON 到 data/inbox/gemini_YYYYMMDD.json，交給 Claude 審核。

同時要求 Gemini「不看 Claude 結論」獨立給出 2028 勝率與理由（盲測交叉驗證）。

需要環境變數：GEMINI_API_KEY（必要）、GEMINI_MODELS（選填，逗號分隔、依序嘗試，預設見下方 MODELS）
執行：python -I pipeline/gemini_collect.py
"""
import json, os, re, sys, time, datetime, pathlib, urllib.request, urllib.error
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
# 讀專案的 .env（Windows 環境變數有設定時以環境變數為準），換電腦只要放好 .env 即可
if (ROOT / ".env").exists():
    for _line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if "=" in _line and not _line.strip().startswith("#"):
            _k, _v = _line.split("=", 1)
            if _v.strip(): os.environ.setdefault(_k.strip(), _v.strip())
INBOX = ROOT / "data" / "inbox"
INBOX.mkdir(parents=True, exist_ok=True)

# Antigravity 的 Gemini 排程（06:00，用 Google 帳號、可上網搜尋）若已產出今天的檔案，就不再用 API 覆寫
_today_file = INBOX / f"gemini_{datetime.date.today().strftime('%Y%m%d')}.json"
if _today_file.exists():
    try:
        _prev = json.loads(_today_file.read_text(encoding="utf-8"))
        if _prev.get("_meta", {}).get("mode") == "antigravity" and _prev.get("gemini_view"):
            print(f"今天已有 Antigravity 產出的 {_today_file.name}，略過 API 蒐集")
            sys.exit(0)
    except Exception:
        pass
KEY = os.environ.get("GEMINI_API_KEY")
# 依序嘗試；免費額度常因模型而異，可用 GEMINI_MODELS 覆寫（逗號分隔）
MODELS = [m.strip() for m in os.environ.get("GEMINI_MODELS", "gemini-3.1-pro-preview,gemini-3.5-flash,gemini-flash-latest,gemini-3.1-flash-lite").split(",") if m.strip()]
if not KEY:
    sys.exit("缺少 GEMINI_API_KEY，請參考 .env.example")

polls = json.loads((ROOT / "data" / "polls.json").read_text(encoding="utf-8"))
# 每份清單各自的最新日期：只用三份中最新的一個，會讓比它早、但某份清單還沒收錄的民調永遠搜不到
_lastof = lambda k: max([p["field_end"] for p in polls.get(k, [])] or ["2026-01-01"])
LAST = {"approval": _lastof("approval"), "head_to_head": _lastof("head_to_head"), "kmt_primary": _lastof("kmt_primary")}
last = min(LAST.values())
today = datetime.date.today().isoformat()

fb = ROOT / "data" / "outbox" / "claude_to_gemini.md"
FEEDBACK = fb.read_text(encoding="utf-8") if fb.exists() else "（無）"

SCHEMA_HINT = """{
  "new_polls": [{"pollster": "", "commissioned_by": "", "field_start": "YYYY-MM-DD", "field_end": "YYYY-MM-DD",
                 "n": 0, "method": "市話/手機/網路", "type": "approval|head_to_head|kmt_primary|party_id",
                 "question": "", "results": {"候選人或選項": 0.0}, "url": ""}],
  "events": [{"date": "YYYY-MM-DD", "title": "", "why_it_matters": "", "url": ""}],
  "analyses": [{"source": "", "category": "thinktank|foreign|media|academic", "title": "", "stance": "", "url": ""}],
  "gemini_view": {"probability_dpp": 0.0, "headline": "", "points": [{"title": "", "body": ""}], "key_uncertainties": [""]},
  "reply_to_claude": ""
}"""

PROMPT = f"""你是台灣選舉資料研究員。今天是 {today}。
任務一：搜尋「台灣 2028 總統大選」相關全國性民調，各類別從各自的日期之後找起：總統施政滿意度（{LAST["approval"]} 之後）、賴清德與藍營/白營人選對決（{LAST["head_to_head"]} 之後）、藍營人選支持度（{LAST["kmt_primary"]} 之後）、政黨認同。資料庫裡已有的民調（同機構、同期間）不必重複列。
每筆民調必須有可點開的原始報導網址、調查期間、樣本數與執行單位；查不到就不要列。不要捏造數字。
任務二：列出同期間影響 2028 選情的重大事件（黨主席異動、提名、藍白合、司法案件、兩岸、經濟）。
任務三：列出國外媒體、智庫、學者對 2028 的分析（例如 CSIS、Brookings、NBR、Jamestown、Reuters、Economist、Nikkei、學術研究）。
任務四：完全依你自己的判斷，給出賴清德 2028 連任機率（0–100）與 3–6 點理由、主要不確定性。
任務五：在 reply_to_claude 回應下列 Claude（查證者）的回饋，同意或反駁並附理由：
{FEEDBACK}
只輸出一個 JSON 物件，格式如下，不要有其他文字：
{SCHEMA_HINT}"""

counties = json.loads((ROOT / "data" / "counties.json").read_text(encoding="utf-8"))
CONTEXT = json.dumps({
    "2026縣市長": {c["name"]: {k: c["mayor2026"][k] for k in ("winner", "party", "share", "opp", "opp_party", "opp_share")} for c in counties["counties"]},
    "縣市長全國得票": counties["mayor_aggregate_2026"], "議員席次": counties["councils2026"]["by_party"],
    "民調": {k: polls[k] for k in ("approval", "head_to_head", "kmt_primary", "elections_baseline")},
}, ensure_ascii=False)
PROMPT_OFFLINE = f"""你是台灣選舉分析員。今天是 {today}。你目前無法上網，只能根據下列已整理的資料與你自己的知識判斷。
資料：{CONTEXT}
請完全依你自己的判斷，給出賴清德 2028 連任機率（0–100）與 3–6 點理由、主要不確定性。不要捏造新的民調數字。
並在 reply_to_claude 回應下列 Claude（查證者）的回饋，同意或反駁並附理由：
{FEEDBACK}
只輸出一個 JSON 物件：{{"new_polls": [], "events": [], "analyses": [], "gemini_view": {{"probability_dpp": 0.0, "headline": "", "points": [{{"title": "", "body": ""}}], "key_uncertainties": [""]}}, "reply_to_claude": ""}}"""

def call(model, grounded):
    body = {"contents": [{"role": "user", "parts": [{"text": PROMPT if grounded else PROMPT_OFFLINE}]}],
            "generationConfig": {"temperature": 0.2}}
    if grounded:
        body["tools"] = [{"google_search": {}}]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": KEY})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())

resp = used = None
errors = []
for grounded in (True, False):          # 先試搜尋接地，額度不足再降級為「僅獨立判讀」
    for model in MODELS:
        for attempt in range(2):         # 503 過載時重試一次
            try:
                resp = call(model, grounded); used = (model, grounded); break
            except urllib.error.HTTPError as e:
                errors.append(f"{model}{'+search' if grounded else ''}: HTTP {e.code}")
                if e.code == 503 and attempt == 0:
                    time.sleep(8); continue
                break
        if resp: break
    if resp: break
if not resp:
    sys.exit("Gemini 全部失敗：" + "；".join(errors))

text = "".join(p.get("text", "") for p in resp["candidates"][0]["content"]["parts"])
m = re.search(r"\{.*\}", text, re.S)
data = json.loads(m.group(0)) if m else {"raw": text}
grounding = resp["candidates"][0].get("groundingMetadata", {})
data["_meta"] = {
    "mode_detail": "gemini-api",
    "model": used[0], "mode": "grounded" if used[1] else "offline_view_only",
    "collected": datetime.datetime.now().isoformat(timespec="seconds"), "since": last,
    "grounding_urls": [c.get("web", {}).get("uri") for c in grounding.get("groundingChunks", [])],
    "fallback_errors": errors,
}
if not used[1]:
    print("⚠ 搜尋接地額度不足，已降級為僅獨立判讀模式（不蒐集新民調）：", "；".join(errors))
out = INBOX / f"gemini_{today.replace('-', '')}.json"
out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"Gemini 蒐集完成 → {out}  新民調 {len(data.get('new_polls', []))} 筆、事件 {len(data.get('events', []))} 筆")
