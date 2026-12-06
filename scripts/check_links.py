"""檢查 data/*.json 引用的所有來源網址是否還能開啟，輸出失效清單到 data/inbox/link_check.json。
只做 GET（部分新聞網站擋 HEAD），逐筆慢速、不重複打同一網站太快。
用法：python -I scripts/check_links.py"""
import json, re, sys, time, pathlib, urllib.request, urllib.error, urllib.parse, collections
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
      "Accept-Language": "zh-TW,zh;q=0.9"}
where = collections.defaultdict(set)
for f in sorted((ROOT / "data").glob("*.json")):
    for u in re.findall(r'https?://[^"\s\\（；，、）]+', f.read_text(encoding="utf-8")):
        where[u.rstrip(".,;)）")].add(f.name)


def check(u):
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?&=%#+~;,@!$'()*"), headers=UA), timeout=25) as r:
                body = r.read(200000).decode("utf-8", "replace")
                return r.status, r.geturl(), body
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): return e.code, u, ""
            last = e.code
        except Exception as e:
            last = type(e).__name__
        time.sleep(3)
    return last, u, ""


bad, last_host = [], {}
for u in sorted(where):
    host = u.split("/")[2]
    if time.time() - last_host.get(host, 0) < 1.5: time.sleep(1.5)
    code, final, body = check(u); last_host[host] = time.time()
    soft404 = code == 200 and (re.search(r"找不到|不存在|已下架|頁面錯誤|404 Not Found|page not found", body[:20000], re.I) and len(body) < 30000)
    home = code == 200 and final.rstrip("/").count("/") <= 2 and u.rstrip("/").count("/") > 2
    if code != 200 or soft404 or home:
        why = "redirect-to-home" if home else ("soft-404" if soft404 else code)
        # 404/410、導回首頁、軟 404 才算「可能失效」；403/429/憑證錯誤/逾時多半是網站擋程式，要用瀏覽器人工確認
        kind = "dead?" if why in (404, 410, "redirect-to-home", "soft-404") else "blocked"
        bad.append({"url": u, "status": why, "kind": kind, "final": final, "files": sorted(where[u])})
        print(kind, why, u, flush=True)
out = ROOT / "data/inbox/link_check.json"; out.parent.mkdir(exist_ok=True)
json.dump(bad, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"checked {len(where)}, dead? {sum(b['kind'] == 'dead?' for b in bad)}, blocked {sum(b['kind'] == 'blocked' for b in bad)} -> {out}")
