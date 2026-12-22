"""每週檢查中選會是否已提供 2026 地方選舉的投開票所層級資料（取代每天測 404 的做法）。
- 2026 開票網站與 all.zip：自 2026-12-02 起回 404（開票網站選後已下架），仍順便測一次。
- 選舉資料庫 votedata：清單檔 https://data.cec.gov.tw/選舉資料庫/voteData.csv（政府資料開放平台 dataset 13119），
  有 2026（115 年）地方公職人員選舉的列就代表已上架。
只讀網頁與清單檔，不下載資料檔（下載前要先問站長）。結果寫入 data/inbox/cec_check.json 並印出摘要。
用法：python -I scripts/check_cec.py      （每日任務在週日、跑 check_links.py 時一起跑）
"""
import json, sys, time, pathlib, datetime, urllib.request, urllib.error, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9"}
SITE = "https://vote.cec.gov.tw/2026-local/zh-TW/TC/index.html"
ZIP = "https://vote.cec.gov.tw/2026-local/assets/all.zip"
VOTEDATA = "https://data.cec.gov.tw/選舉資料庫/voteData.csv"
KEYS_YEAR = ("2026", "115")
KEYS_KIND = ("地方", "縣市長", "直轄市長", "議員")


def get(url, limit=400000, method="GET"):
    """回傳 (狀態碼或錯誤名, 最終網址, 內容前段)。不跟隨轉址到別的網站時也會記下最終網址。"""
    q = urllib.parse.quote(url, safe=":/?&=%#+~;,@!$'()*")
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers=UA, method=method), timeout=30) as r:
                body = r.read(limit) if method == "GET" else b""
                for enc in ("utf-8-sig", "big5", "cp950"):
                    try:
                        return r.status, r.geturl(), body.decode(enc)
                    except UnicodeDecodeError:
                        continue
                return r.status, r.geturl(), body.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                return e.code, url, ""
            last = e.code
        except Exception as e:  # 連線錯誤、逾時
            last = type(e).__name__
        time.sleep(5)
    return last, url, ""


def main():
    out = {"checked": datetime.datetime.now().isoformat(timespec="minutes"), "items": []}
    st, final, body = get(SITE, 200000)
    # 網站過載或下架時會轉回首頁：200 但不是 2026-local 的頁面
    live = st == 200 and "2026-local" in final and ("115" in body or "2026" in body)
    out["items"].append({"name": "2026 開票網站", "url": SITE, "status": st, "final_url": final, "available": live})
    st, final, _ = get(ZIP, method="HEAD")
    out["items"].append({"name": "2026 投開票所 all.zip", "url": ZIP, "status": st, "final_url": final,
                         "available": st == 200 and final.endswith("all.zip")})
    st, final, body = get(VOTEDATA, 2000000)
    rows = [ln.strip() for ln in body.splitlines() if any(y in ln for y in KEYS_YEAR) and any(k in ln for k in KEYS_KIND)] if st == 200 else []
    out["items"].append({"name": "選舉資料庫 votedata 清單", "url": VOTEDATA, "status": st, "final_url": final,
                         "available": bool(rows), "matching_rows": rows[:20], "total_lines": len(body.splitlines())})
    dst = ROOT / "data" / "inbox" / "cec_check.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for it in out["items"]:
        mark = "已提供" if it["available"] else ("無法連線，下週再測" if not isinstance(it["status"], int) else "尚未提供")
        print(f"[中選會] {it['name']}：{mark}（{'HTTP ' if isinstance(it['status'], int) else ''}{it['status']}）")
        for r in it.get("matching_rows", [])[:5]:
            print("    ", r[:200])
    if any(it["available"] for it in out["items"]):
        print("→ 有 2026 投開票所資料可用：先告訴站長，經同意再下載，用來修正 16 縣市沿用 2024 投開票所對照的誤差。")
    return out


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8", errors="replace")
    main()
