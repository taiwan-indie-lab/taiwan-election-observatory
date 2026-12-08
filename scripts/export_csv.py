"""開放資料：把網站主要數字匯出成 CSV（UTF-8 BOM，Excel 可直接開）→ site/opendata/，清單寫入 data/opendata.json。
由 build.py 每次呼叫。"""
import csv, json, pathlib, datetime, io

LICENSE = "CC BY 4.0（請註明「台灣選舉觀測站」及中選會等原始來源）"


def _write(path, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf); w.writerow(header); w.writerows(rows)
    path.write_text("﻿" + buf.getvalue(), encoding="utf-8", newline="")  # 不讓 Windows 把 \r\n 再轉成 \r\r\n（Excel 會多出空白列）
    return len(rows)


def build(D, SITE):
    J = lambda n: json.loads((D / f"{n}.json").read_text(encoding="utf-8"))
    out = SITE / "opendata"; out.mkdir(exist_ok=True)
    cs, fc = J("counties")["counties"], J("forecast")
    names = {c["id"]: c["name"] for c in cs}
    files = []
    mu = sorted(fc["matchups"], key=lambda m: -m["likelihood"])
    # 1. 縣市
    rows = []
    for c in cs:
        p, m, cd = c["pres2024"], c["mayor2026"], fc["county_detail"].get(c["id"], {})
        rows.append([c["id"], c["name"], c["region"], p["DPP"], p["KMT"], p["TPP"], m["winner"], m["party"], m["share"], m["opp"], m.get("opp_party", ""), m["opp_share"],
                     (c.get("council2026") or {}).get("DPP", ""), (c.get("council2026") or {}).get("KMT", ""), (c.get("council2026") or {}).get("TPP", ""),
                     fc["county_pvi"].get(c["id"], ""), mu[0]["county_dpp_prob"].get(c["id"], "")])
    n = _write(out / "counties_2028.csv", ["id", "縣市", "區域", "2024總統_民進黨%", "2024總統_國民黨%", "2024總統_民眾黨%", "2026縣市長當選人", "當選人政黨", "當選得票%", "次高票", "次高票政黨", "次高票%",
                                           "2026議員席次_民進黨", "2026議員席次_國民黨", "2026議員席次_民眾黨", "2028政治傾向值(正=偏綠)", f"2028綠營勝率%({mu[0]['label']})"], rows)
    files.append({"path": "opendata/counties_2028.csv", "title": "22 縣市：歷次結果與 2028 預測", "rows": n, "desc": "2024 總統、2026 縣市長與議員席次、政治傾向值、2028 最可能對決的縣市勝率"})
    # 2. 立委選區
    lm = J("legis_2026mayor")["districts"]
    rows = [[d["key"], names[d["county"]], d["no"], d["winner2024"], d["party2024"], d["d2p"], (lm.get(d["key"]) or {}).get("DPP", ""), (lm.get(d["key"]) or {}).get("KMT", ""),
             (lm.get(d["key"]) or {}).get("coverage", ""), d["proj2028"], d["dpp_win_prob"]] for d in fc["legislative"]["districts"]]
    n = _write(out / "legislative_districts_2028.csv", ["選區代碼", "縣市", "選區", "2024當選人", "2024政黨", "2024綠營二黨%", "2026縣市長_民進黨%", "2026縣市長_國民黨%", "2026村里涵蓋率%", "2028預估綠營二黨%", "2028綠營勝率%"], rows)
    files.append({"path": "opendata/legislative_districts_2028.csv", "title": "73 個立委選區：2024、2026 與 2028 預測", "rows": n, "desc": "第 11 屆選區；2026 縣市長得票依村里加總"})
    # 3. 對決情境
    rows = [[m["label"], m["type"], m["likelihood"], m["dpp_win_prob"], m["dpp_two_party_median"], m["dpp_two_party_p10"], m["dpp_two_party_p90"]] for m in mu]
    n = _write(out / "matchups_2028.csv", ["對決情境", "類型", "發生機率權重", "賴清德勝率%", "綠營二黨得票中位數%", "10百分位", "90百分位"], rows)
    files.append({"path": "opendata/matchups_2028.csv", "title": "2028 總統對決情境", "rows": n, "desc": "各情境勝率與得票區間（20,000 次模擬）"})
    # 4. 各村里 2026 得票
    vv = J("village_votes")["county"]
    RACE = (("mayor", "縣市長", None), ("council", "議員", "council_no"), ("town", "鄉鎮市長", None), ("rep", "鄉鎮市民代表", "rep_no"))
    for cid in sorted(vv, key=lambda k: list(names).index(k) if k in names else 99):
        rows = []
        for t, vs in vv[cid].items():
            for v, rec in vs.items():
                for k, lab, no in RACE:
                    for r in rec.get(k) or []:
                        rows.append([names.get(cid, cid), t, v, lab, rec.get(no, "") if no else "", r[0], r[1], r[2]])
        if not rows:
            continue
        n = _write(out / f"village_votes_2026_{cid}.csv", ["縣市", "鄉鎮市區", "村里", "選舉", "選區", "候選人", "政黨", "得票率%"], rows)
        files.append({"path": f"opendata/village_votes_2026_{cid}.csv", "title": names.get(cid, cid), "rows": n, "desc": "", "county": cid})
    man = {"updated": datetime.date.today().isoformat(), "license": LICENSE, "files": files}
    (D / "opendata.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    return man


if __name__ == "__main__":
    R = pathlib.Path(__file__).resolve().parent.parent
    m = build(R / "data", R / "site")
    print(len(m["files"]), "files")
