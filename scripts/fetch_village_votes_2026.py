"""用法：python -I scripts/fetch_village_votes_2026.py（快取在 data/inbox/cec26，可中斷續跑；只跑一個）。之後執行 scripts/agg_village_votes_2026.py。
2026 各村里得票（縣市長、議員、鄉鎮市長、鄉鎮市民代表）— 穩健版。
- 中選會網站在負載高時會回傳首頁（200 但不是資料）→ 一律檢查內容、重試。
- 投開票所→村里：六都用各村里 _PS.json（官方）；16 縣市用「2024 該鄉鎮投開票所的村里順序」＋「2026 各村里投開票所數」重建，
  只有各村里所數加總＝2026 該鄉鎮投開票所總數時才採用（六都驗證：一致時 100% 正確）。
- 原始各所結果寫入 raw.jsonl，可中斷續跑。
"""
import json, sys, time, re, pathlib, collections, concurrent.futures as cf, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")
S = pathlib.Path(__file__).resolve().parent.parent / "data" / "inbox"
D = S / "cec26"; RAW = D / "raw.jsonl"
t = json.load(open(D / "tree.json", encoding="utf-8"))
B = "https://vote.cec.gov.tw/2026-local/zh-TW/"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
PARTY = {"民主進步黨": "DPP", "中國國民黨": "KMT", "台灣民眾黨": "TPP", "無黨籍及未經政黨推薦": "IND"}
N = lambda s: s.replace("台", "臺")

def fetch(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return 404 if e.code == 404 else None
    except Exception:
        return None
def get_json(u, tries=6):
    for i in range(tries):
        h = fetch(u)
        if h == 404: return None
        if h:
            try: return json.loads(h)
            except Exception: pass
        time.sleep(1.5 * (i + 1))
    return "FAIL"
def parse(h):
    txt = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S); rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", txt, flags=re.S):
        cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)]
        if len(cells) >= 7 and re.match(r"^\d+$", cells[1] or ""):
            rows.append([cells[2], PARTY.get(cells[6], cells[6]), int(cells[4].replace(",", ""))])
    return rows
def get_rows(u, tries=6):
    for i in range(tries):
        h = fetch(u)
        if h == 404: return None
        if h and "候選人得票數" in h:
            return parse(h)
        time.sleep(1.5 * (i + 1))
    return "FAIL"
def get_count(u, tries=6):
    for i in range(tries):
        h = fetch(u)
        if h and h != 404:
            m = re.search(r"已送投票所數/總投票所數:\s*\d+/(\d+)", re.sub(r"<[^>]+>", " ", h))
            if m: return int(m.group(1))
        time.sleep(1.5 * (i + 1))
    return None

POOL = 2
m24 = collections.defaultdict(dict)
for k, v in json.load(open(D / "station_village_2024.json", encoding="utf-8")).items():
    c, tw, b = k.split("|"); m24[(c, tw)][int(b)] = v[0]

# ---------- 1) 投開票所 → 村里 ----------
MAPF = D / "st2v_2026.json"
if MAPF.exists():
    st2v = {tuple(k.split("|")): v for k, v in json.load(open(MAPF, encoding="utf-8")).items()}; skipped = []
    print("mapping loaded", len(st2v), flush=True)
else:
    st2v = {}; skipped = []
    towns = []
    for k in t["_AREAROOT"]["next"]:
        n = t[k]
        for ch in n["next"]:
            towns.append((k, ch))
    def map_town(kc):
        k, ch = kc; n = t[k]; c = n["serial"]["c"]; cn = N(n["zh"]); town = t[ch]; tn = N(town[2]); out = {}
        vs = [t[vn] for vn in town[4]]
        if "CM" in n.get("tags", []):
            for v in vs:
                ps = get_json(f"{B}TV/{c}00{town[1]}{v[1]}0000_PS.json")
                if ps == "FAIL" or ps is None: continue
                for s in ps: out.setdefault((cn, tn, str(s).zfill(4)), []).append(N(v[2]))
            return out, None
        ps = get_json(f"{B}TC/{c}00{town[1]}0000000_PS.json")
        if not isinstance(ps, list): return {}, (cn, tn, "no PS")
        k26 = {N(v[2]): get_count(f"{B}TV/{c}00{town[1]}{v[1]}0000.html") for v in vs}
        if sum(x or 0 for x in k26.values()) != len(ps): return {}, (cn, tn, f"sum {sum(x or 0 for x in k26.values())} != {len(ps)}")
        order = []
        for s in sorted(m24[(cn, tn)]):
            v = m24[(cn, tn)][s]
            if v not in order: order.append(v)
        order += [v for v in k26 if v not in order]
        seq = [v for v in order for _ in range(k26.get(v) or 0)]
        for i, s in enumerate(sorted(int(x) for x in ps)):
            out[(cn, tn, str(s).zfill(4))] = [seq[i]]
        return out, None
    with cf.ThreadPoolExecutor(POOL) as ex:
        for i, (m, sk) in enumerate(ex.map(map_town, towns)):
            st2v.update(m)
            if sk: skipped.append(sk)
            if i % 40 == 0: print("towns", i, "/", len(towns), "stations", len(st2v), "skipped", len(skipped), flush=True)
    json.dump({"|".join(k): v for k, v in st2v.items()}, open(MAPF, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(skipped, open(D / "st2v_skipped.json", "w", encoding="utf-8"), ensure_ascii=False)
    print("mapping done", len(st2v), "skipped towns", len(skipped), skipped[:10], flush=True)

# ---------- 2) 各選舉的投開票所頁 ----------
jobs = []
for k in t["_AREAROOT"]["next"]:
    n = t[k]; c = n["serial"]["c"]; cn = N(n["zh"])
    for ch in n["next"]:
        T = t[ch]; tn, d = N(T[2]), T[1]
        for race, pre in (("mayor", "TC"), ("town", "TD")):
            ps = get_json(f"{B}{pre}/{c}00{d}0000000_PS.json")
            if isinstance(ps, list):
                jobs += [(race, None, cn, tn, str(s).zfill(4), f"{B}{pre}/{c}00{d}000{str(s).zfill(4)}.html") for s in ps]
        ov = [o for o in (T[5] if len(T) > 5 else []) if o["conditions"].get("ancestors") == ["Ifd0"] and "next" in o["mutations"]]
        for dn in (ov[0]["mutations"]["next"] if ov else []):
            v = t[dn]; no, yy = (v["num"], v["serial"]["y"]) if isinstance(v, dict) else (v[1], v[2])
            for pre in ("T4", "T6"):
                ps = get_json(f"{B}{pre}/{c}{yy}{d}0000000_PS.json")
                if isinstance(ps, list):
                    jobs += [("rep", no, cn, tn, str(s).zfill(4), f"{B}{pre}/{c}{yy}{d}000{str(s).zfill(4)}.html") for s in ps]; break
    ovq = [o for o in n.get("overrides", []) if o["conditions"].get("ancestors") == ["qbd0"]]
    for dn in ovq[0]["mutations"]["next"]:
        v = t[dn]
        if v[0] != 3: continue
        for x in v[-1]:
            tn, d = N(t[x][2]), t[x][1]
            ps = get_json(f"{B}T1/{c}{v[2]}{d}0000000_PS.json")
            if isinstance(ps, list):
                jobs += [("council", v[1], cn, tn, str(s).zfill(4), f"{B}T1/{c}{v[2]}{d}000{str(s).zfill(4)}.html") for s in ps]
jobs = [j for j in jobs if (j[2], j[3], j[4]) in st2v]
done = set()
if RAW.exists():
    for line in open(RAW, encoding="utf-8"):
        done.add(json.loads(line)["u"])
todo = [j for j in jobs if j[5] not in done]
print("station pages", len(jobs), "todo", len(todo), flush=True)
fail = 0; streak = 0
with open(RAW, "a", encoding="utf-8") as fo, cf.ThreadPoolExecutor(POOL) as ex:
    for i, (j, rows) in enumerate(ex.map(lambda j: (j, get_rows(j[5])), todo)):
        if rows == "FAIL" or rows is None:
            fail += 1; streak += 1
            if streak >= 100: print("site keeps failing (rate limit?) — stop; rerun later to resume", flush=True); ex.shutdown(cancel_futures=True); break
            continue
        streak = 0
        fo.write(json.dumps({"u": j[5], "race": j[0], "no": j[1], "c": j[2], "t": j[3], "s": j[4], "rows": rows}, ensure_ascii=False) + "\n")
        if i % 2000 == 0: fo.flush(); print("pages", i, "/", len(todo), "fail", fail, flush=True)

# ---------- 3) 加總到村里 ----------
agg = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(float))); nos = {}
for line in open(RAW, encoding="utf-8"):
    r = json.loads(line); vs = st2v.get((r["c"], r["t"], r["s"]), [])
    for v in vs:
        for name, p, n in r["rows"]:
            agg[(r["c"], r["t"], v)][r["race"]][(name, p)] += n / len(vs)
        if r["no"] is not None: nos[(r["c"], r["t"], v, r["race"])] = r["no"]
out = {}
for (c, tn, v), races in agg.items():
    rec = {}
    for race, cand in races.items():
        tot = sum(cand.values()) or 1
        rec[race] = [[n, p, round(x / tot * 100, 2), round(x)] for (n, p), x in sorted(cand.items(), key=lambda kv: -kv[1])]
        if (c, tn, v, race) in nos: rec[f"{race}_no"] = nos[(c, tn, v, race)]
    out.setdefault(c, {}).setdefault(tn, {})[v] = rec
json.dump(out, open(D / "village_votes_ALL.json", "w", encoding="utf-8"), ensure_ascii=False)
print("done; page fails", fail, "villages", len(agg), {k: sum(1 for r in agg.values() if k in r) for k in ("mayor", "council", "town", "rep")})
