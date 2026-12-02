"""模型回測 → data/backtest.json（build.py 每次重算；不呼叫任何 AI API）。
檢驗本站模型的核心假設「2024 基本盤 + 全國一致擺盪」能多準地預測已知的真實結果：
  1. 縣市：2024 總統（柯票依模型流向分配）+ 全國擺盪 → 預測 2026 縣市長綠營二陣營得票與勝負
  2. 立委選區：2024 立委綠營二黨得票 + 全國擺盪 → 預測 2026 縣市長在該選區的綠營二陣營得票
  3. 2024 立委區域席次重現（樣本內校準）
只用 data/*.json 既有數字。
"""
import json, pathlib, statistics


def build(D):
    J = lambda n: json.loads((D / f"{n}.json").read_text(encoding="utf-8"))
    cs, fc, polls = J("counties"), J("forecast"), J("polls")
    T = fc["assumptions"]["tpp_transfer"]
    two = lambda d, k, t: (d + t * T["to_dpp"]) / (d + t * T["to_dpp"] + k + t * T["to_opp"]) * 100
    P = polls["elections_baseline"]["2024_president"]
    base = two(P["DPP"], P["KMT"], P["TPP"])
    A = cs["mayor_aggregate_2026"]
    nat26 = A["DPP"] / (A["DPP"] + A["KMT"] + A.get("TPP", 0)) * 100
    swing = nat26 - base
    tests = []

    # 1. 縣市長
    rows, err, hit, n = [], [], 0, 0
    for c in cs["counties"]:
        m = c["mayor2026"]
        ps = {m["party"]: m["share"], m.get("opp_party"): m["opp_share"]}
        if "DPP" not in ps or not ({"KMT", "TPP"} & set(ps)):
            continue  # 綠 vs 無黨籍等非兩陣營對決不列入
        opp = ps.get("KMT", ps.get("TPP"))
        act = ps["DPP"] / (ps["DPP"] + opp) * 100
        p = c["pres2024"]
        pred = two(p["DPP"], p["KMT"], p["TPP"]) + swing
        e = act - pred; err.append(abs(e)); n += 1
        ok = (pred > 50) == (act > 50); hit += ok
        rows.append({"cells": [c["name"], f"{pred:.1f}%", f"{act:.1f}%", f"{e:+.1f}", "✓" if ok else "✗"], "miss": not ok})
    rows.sort(key=lambda r: -abs(float(r["cells"][3])))
    mae1 = statistics.mean(err)
    tests.append({"title": "縣市長勝負（2026）", "headline": f"{hit}/{n} 正確", "mae": round(mae1, 1),
                  "method": f"用 2024 總統各縣市得票（柯文哲票按模型假設 {T['to_dpp']:.0%} 流向綠、{T['to_opp']:.0%} 流向藍）算出綠營二陣營得票，再加上全國一致擺盪 {swing:+.1f} 點（2026 縣市長全國綠營二陣營 {nat26:.1f}% 減 2024 的 {base:.1f}%），預測各縣市長結果。只計綠營對藍營（含嘉義市藍白合）的 {n} 個縣市；平均絕對誤差 {mae1:.1f} 點。全國擺盪用的是開票後的實際值，所以這是檢驗「地方差異」能否被 2024 基本盤解釋，不是事前預測。",
                  "cols": ["縣市", "預測綠營", "實際綠營", "誤差", "勝負"], "rows": rows})

    # 2. 立委選區
    lm = J("legis_2026mayor")["districts"]
    rows, err, hit, n, xs, ys, skipped = [], [], 0, 0, [], [], 0
    names = {c["id"]: c["name"] for c in cs["counties"]}
    for d in fc["legislative"]["districts"]:
        m = lm.get(d["key"])
        if not m or m["coverage"] < 99.9 or not m["DPP"] or not m["KMT"]:
            continue
        if not 20 <= d["d2p"] <= 80:
            skipped += 1; continue  # 2024 一方未提名或實力懸殊的選區，二黨得票不具比較意義
        act = m["DPP"] / (m["DPP"] + m["KMT"]) * 100
        pred = d["d2p"] + swing
        e = act - pred; err.append(abs(e)); n += 1; xs.append(pred); ys.append(act)
        ok = (pred > 50) == (act > 50); hit += ok
        rows.append({"cells": [f'{names[d["county"]]}第{d["no"]}區', f"{pred:.1f}%", f"{act:.1f}%", f"{e:+.1f}", "✓" if ok else "✗"], "miss": not ok})
    rows.sort(key=lambda r: -abs(float(r["cells"][3])))
    r = statistics.correlation(xs, ys) if n > 2 else None
    mae2 = statistics.mean(err) if err else None
    tests.append({"title": "立委選區藍綠方向（2026 縣市長票）", "headline": f"{hit}/{n} 一致", "mae": round(mae2, 1) if mae2 else None,
                  "method": f"用 2024 立委各選區的綠營二黨得票（第三人票依陣營分配）加上同一個全國擺盪，預測 2026 縣市長選票在該選區的綠營二陣營得票（只計各里得票完整驗證、且綠藍都有提名的 {n} 個選區；另有 {skipped} 區 2024 綠營二黨得票低於 20% 或高於 80%（一方未提名或實力懸殊），不具比較意義而排除）。平均絕對誤差 {mae2:.1f} 點、相關係數 {r:.2f}。立委與縣市長是不同選舉，候選人效應大，所以誤差比縣市層級大是預期中的事；這也是模型在每個選區另加 ±3 點隨機誤差的原因。",
                  "cols": ["選區", "預測綠營", "2026 縣市長綠營", "誤差", "方向"], "rows": rows})

    # 3. 2024 立委區域席次重現（樣本內）
    LD = fc["legislative"]["districts"]
    pred_d = sum(1 for d in LD if d["d2p"] > 50)
    act_d = sum(1 for d in LD if d["party2024"] == "DPP")
    miss = [d for d in LD if (d["d2p"] > 50) != (d["party2024"] == "DPP")]
    tests.append({"title": "2024 立委區域席次重現", "headline": f"綠 {pred_d} 對實際 {act_d}",
                  "method": f"把 2024 各選區得票依模型的第三人票分配規則換算成綠營二黨得票，看能否還原 2024 實際當選結果：模型判綠 {pred_d} 席、實際民進黨 {act_d} 席，{len(miss)} 區不一致。這是用來校準規則的樣本內檢查，只證明換算規則合理，不代表預測能力。",
                  "cols": ["選區", "綠營二黨得票", "2024 當選"], "rows": [{"cells": [f'{names[d["county"]]}第{d["no"]}區', f'{d["d2p"]:.1f}%', d["winner2024"]], "miss": True} for d in miss]})

    out = {"_note": "由 scripts/backtest.py 依網站資料自動計算", "swing": round(swing, 2), "tests": tests,
           "reading": f"縣市層級，2024 基本盤加一致擺盪能解釋大部分地方差異（平均誤差約 {mae1:.0f} 點），誤差大的多是候選人個人因素明顯的縣市。選區層級誤差較大（約 {mae2:.0f} 點），所以模型對個別選區給的勝率刻意保守：預估得票在 47–53% 之間的選區，勝率都會落在中間區段，不宜當成確定結果。",
           "caveat": "限制：本站在 2024 之後才建立，沒有真正「事前公布、事後檢驗」的紀錄；以上是用已知結果反推方法的誤差。從現在起，每天的預測都存入預測登記簿（forecast_registry），2028 開票後會公開比對。總統層級另見「證據」章節的政黨認同歷屆回測。"}
    (D / "backtest.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    o = build(pathlib.Path(__file__).resolve().parent.parent / "data")
    for t in o["tests"]:
        print(t["title"], t["headline"], t.get("mae"))
