"""補建先前因中選會網站過載而失敗的「投開票所→村里」對照（st2v_skipped.json 與六都漏抓的區），寫回 st2v_2026.json。
之後依序執行 fetch_village_votes_2026.py → agg_village_votes_2026.py → merge_village_votes.py → make_villages.py。
規則與 fetch_village_votes_2026.py 相同：六都用各村里 _PS.json；其他縣市只在「各村里所數加總＝該鄉鎮總所數」時採用。
用法：python -I scripts/remap_missing_2026.py（一次只跑一個，慢速逐筆）"""
import json, sys, time, re, pathlib, collections, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")
D = pathlib.Path(__file__).resolve().parent.parent / "data" / "inbox" / "cec26"
t = json.load(open(D / "tree.json", encoding="utf-8"))
B = "https://vote.cec.gov.tw/2026-local/zh-TW/"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
N = lambda s: s.replace("台", "臺")


def fetch(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return 404 if e.code == 404 else None
    except Exception:
        return None


def get_json(u, tries=8):
    for i in range(tries):
        h = fetch(u)
        if h == 404: return None
        if h:
            try: return json.loads(h)
            except Exception: pass
        time.sleep(2 * (i + 1))
    return "FAIL"


def get_count(u, tries=8):
    for i in range(tries):
        h = fetch(u)
        if h and h != 404:
            m = re.search(r"已送投票所數/總投票所數:\s*\d+/(\d+)", re.sub(r"<[^>]+>", " ", h))
            if m: return int(m.group(1))
        time.sleep(2 * (i + 1))
    return None


MAPF = D / "st2v_2026.json"
st2v = json.load(open(MAPF, encoding="utf-8"))
mapped_towns = {tuple(k.split("|")[:2]) for k in st2v}
m24 = collections.defaultdict(dict)
for k, v in json.load(open(D / "station_village_2024.json", encoding="utf-8")).items():
    c, tw, b = k.split("|"); m24[(c, tw)][int(b)] = v[0]
SKIP_COUNTY = {"連江縣"}  # 一所服務多村、各村所數加總大於總所數，無法用此法重建
still, added = [], 0
for k in t["_AREAROOT"]["next"]:
    n = t[k]; c = n["serial"]["c"]; cn = N(n["zh"])
    if cn in SKIP_COUNTY: continue
    for ch in n["next"]:
        town = t[ch]; tn = N(town[2])
        if (cn, tn) in mapped_towns: continue
        vs = [t[vn] for vn in town[4]]; out = {}
        if "CM" in n.get("tags", []):
            ok = True
            for v in vs:
                ps = get_json(f"{B}TV/{c}00{town[1]}{v[1]}0000_PS.json")
                if not isinstance(ps, list): ok = False; continue
                for s in ps: out.setdefault(f"{cn}|{tn}|{str(s).zfill(4)}", []).append(N(v[2]))
            if not ok: still.append((cn, tn, "PS fail")); continue
        else:
            ps = get_json(f"{B}TC/{c}00{town[1]}0000000_PS.json")
            if not isinstance(ps, list): still.append((cn, tn, "no PS")); continue
            k26 = {N(v[2]): get_count(f"{B}TV/{c}00{town[1]}{v[1]}0000.html") for v in vs}
            tot = sum(x or 0 for x in k26.values())
            if tot != len(ps) or any(x is None for x in k26.values()):
                still.append((cn, tn, f"sum {tot} != {len(ps)}, missing {sum(1 for x in k26.values() if x is None)}")); continue
            order = []
            for s in sorted(m24[(cn, tn)]):
                v = m24[(cn, tn)][s]
                if v not in order: order.append(v)
            order += [v for v in k26 if v not in order]
            seq = [v for v in order for _ in range(k26.get(v) or 0)]
            for i, s in enumerate(sorted(int(x) for x in ps)):
                out[f"{cn}|{tn}|{str(s).zfill(4)}"] = [seq[i]]
        st2v.update(out); added += 1
        print("mapped", cn, tn, len(out), flush=True)
json.dump(st2v, open(MAPF, "w", encoding="utf-8"), ensure_ascii=False)
json.dump(still, open(D / "st2v_skipped.json", "w", encoding="utf-8"), ensure_ascii=False)
print("added towns", added, "still skipped", still)
