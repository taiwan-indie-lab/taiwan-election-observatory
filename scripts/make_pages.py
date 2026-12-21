"""靜態頁面（讓搜尋引擎找得到）→ site/c/{縣市}.html、site/en.html、site/privacy.html、site/sitemap.xml、site/robots.txt
內容只取自 data/*.json（與主網站相同的數字與出處），build.py 每次重產。"""
import json, pathlib, datetime, html

BASE = "https://taiwan-indie-lab.github.io/taiwan-election-observatory/"
PN = {"DPP": "民進黨", "KMT": "國民黨", "TPP": "民眾黨", "IND": "無黨籍"}
PE = {"DPP": "DPP", "KMT": "KMT", "TPP": "TPP", "IND": "Independent"}
E = html.escape
CSS = """body{font-family:system-ui,"Noto Sans TC","Microsoft JhengHei",sans-serif;background:#f6f5f1;color:#1d1d1f;margin:0;line-height:1.7}
main{max-width:860px;margin:0 auto;padding:24px 18px 60px}a{color:#b4572b}h1{font-size:1.7rem;margin:.2em 0}h2{font-size:1.2rem;margin-top:1.8em;border-bottom:2px solid #e3e1da;padding-bottom:.2em}
.nav{font-size:.9rem;color:#6b6b70}.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:14px 0}.kpi div{background:#fff;border:1px solid #e3e1da;border-radius:10px;padding:10px 12px}
.kpi b{display:block;font-size:1.5rem}.kpi span{font-size:.85rem;color:#6b6b70}table{border-collapse:collapse;width:100%;font-size:.92rem;background:#fff}td,th{border-bottom:1px solid #e3e1da;padding:6px 8px;text-align:left}
th{background:#efede6}.d{color:#2e8b2e;font-weight:700}.k{color:#2547a8;font-weight:700}.t{color:#1ba3c6;font-weight:700}.hint{color:#6b6b70;font-size:.88rem}.cta{display:inline-block;background:#b4572b;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;margin:6px 0}
.wrap{overflow-x:auto}ul.src{font-size:.85rem;color:#6b6b70}"""


def page(title, desc, body, path, lang="zh-Hant-TW", img=True):
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{BASE}{path}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{BASE}{path}"><meta property="og:type" content="article">
{f'<meta property="og:image" content="{BASE}og.png"><meta name="twitter:card" content="summary_large_image">' if img else ''}
<link rel="icon" type="image/png" sizes="32x32" href="{'../' if '/' in path else ''}icons/favicon-32.png"><style>{CSS}</style></head><body><main>{body}
<p class="hint" style="margin-top:3em">台灣選舉觀測站：獨立、每日更新的選舉資料與機率模型。數字為模型推估，非民調；資料來源：中選會、內政部、政大選研中心等。<a href="{'../' if '/' in path else ''}privacy.html">隱私權政策</a></p></main></body></html>"""


ROM = {"賴清德": "Lai Ching-te", "蔣萬安": "Chiang Wan-an", "盧秀燕": "Lu Shiow-yen", "韓國瑜": "Han Kuo-yu", "鄭麗文": "Cheng Li-wun",
       "黃國昌": "Huang Kuo-chang", "柯文哲": "Ko Wen-je", "侯友宜": "Hou Yu-ih", "朱立倫": "Eric Chu", "民眾黨人選（未定）": "TPP nominee (TBD)"}


def en_label(m):
    r = lambda n: ROM.get(n, n)
    if m.get("tpp_candidate"):
        return f"Lai vs {r(m['opp'])} (KMT) vs {r(m['tpp_candidate'])} (TPP) — three-way"
    return f"Lai vs {r(m['opp'])} — joint KMT–TPP ticket"


def mz(x):
    return f"{x['DPP']:.1f}／{x['KMT']:.1f}" if x else "—"


def cls(p):
    return {"DPP": "d", "KMT": "k", "TPP": "t"}.get(p, "")


def build(D, SITE):
    J = lambda n: json.loads((D / f"{n}.json").read_text(encoding="utf-8"))
    cs, fc, pol = J("counties")["counties"], J("forecast"), J("policies")
    dist = J("districts")["county"]; lm = J("legis_2026mayor")["districts"]
    today = datetime.date.today().isoformat()
    mu = sorted(fc["matchups"], key=lambda m: -m["likelihood"])[0]
    (SITE / "c").mkdir(exist_ok=True)
    urls = [("", "daily"), ("en.html", "daily"), ("guide.html", "monthly"), ("privacy.html", "yearly")]
    LG = fc["legislative"]
    for c in cs:
        cid, nm, m, p = c["id"], c["name"], c["mayor2026"], c["pres2024"]
        lean = fc["county_pvi"].get(cid, 0); tag = "偏綠" if lean > 3 else "偏藍" if lean < -3 else "藍綠相近"
        prob = mu["county_dpp_prob"].get(cid)
        ds = [d for d in LG["districts"] if d["county"] == cid]
        towns = dist.get(cid, {})
        cands = pol.get("mayors2026", {}).get(cid, [])
        title = f"{nm} 選舉結果與 2028 預測｜2026 縣市長各區得票、立委選區｜台灣選舉觀測站"
        desc = f"{nm} 2026 縣市長 {m['winner']}（{PN.get(m['party'], '無黨籍')}）{m['share']:.2f}% 當選；各鄉鎮市區得票、{len(ds)} 個立委選區 2028 模型勝率、2024 總統得票、候選人政見與出處。每日更新。"
        b = [f'<p class="nav"><a href="../index.html">台灣選舉觀測站</a> › 縣市 › {E(nm)}　·　更新 {today}</p>',
             f"<h1>{E(nm)}：選舉結果與 2028 預測</h1>",
             f'<div class="kpi"><div><b class="{cls(m["party"])}">{E(m["winner"])} {m["share"]:.2f}%</b><span>2026 縣市長當選（{PN.get(m["party"], "無黨籍")}）{"・政黨輪替" if m.get("flip") else ""}</span></div>'
             f'<div><b>{E(m["opp"])} {m["opp_share"]:.2f}%</b><span>次高票（{PN.get(m.get("opp_party"), "無黨籍")}）</span></div>'
             f'<div><b>{tag} {lean:+.1f}</b><span>2028 政治傾向值（正值偏綠）</span></div>'
             + (f'<div><b>{prob:.0f}%</b><span>賴清德在本縣市勝出機率（{E(mu["label"])}）</span></div>' if prob is not None else "") + "</div>",
             f'<a class="cta" href="../index.html#map">看互動地圖與各村里得票 →</a>']
        an = pol.get("mayor_analysis", {}).get(cid)
        if an:
            b.append(f"<h2>AI 分析（依資料自動產生）</h2><p>{E(an)}</p>")
        b.append(f'<h2>2024 總統得票</h2><p><span class="d">賴清德 {p["DPP"]:.2f}%</span>　<span class="k">侯友宜 {p["KMT"]:.2f}%</span>　<span class="t">柯文哲 {p["TPP"]:.2f}%</span></p>')
        if towns:
            rows = []
            for t, x in sorted(towns.items(), key=lambda kv: -(kv[1].get("pop") or 0)):
                mm = x.get("mayor2026") or []
                top = " ／ ".join(f'<span class="{cls(r[1])}">{E(r[0])} {r[2]:.1f}%</span>' for r in mm[:2])
                pp = x.get("pres2024") or {}
                rows.append(f"<tr><td>{E(t)}</td><td>{top}</td><td>{pp.get('DPP', 0):.1f}／{pp.get('KMT', 0):.1f}／{pp.get('TPP', 0):.1f}</td></tr>")
            b.append(f'<h2>各鄉鎮市區：2026 縣市長與 2024 總統</h2><div class="wrap"><table><tr><th>鄉鎮市區</th><th>2026 縣市長（前兩名）</th><th>2024 總統 綠／藍／白 %</th></tr>{"".join(rows)}</table></div>')
        if ds:
            rows = [f'<tr><td>{"第 " + str(d["no"]) + " 選區" if len(ds) > 1 else "全縣"}</td><td class="{cls(d["party2024"])}">{E(d["winner2024"])}</td><td>{d["d2p"]:.1f}%</td>'
                    f'<td>{mz(lm.get(d["key"]))}</td><td><b>{d["dpp_win_prob"]:.0f}%</b></td></tr>' for d in ds]
            b.append(f'<h2>立委選區：2028 模型</h2><div class="wrap"><table><tr><th>選區</th><th>2024 當選</th><th>2024 綠營二黨</th><th>2026 縣市長 綠／藍</th><th>2028 綠營勝率</th></tr>{"".join(rows)}</table></div>'
                     '<p class="hint">第 11 屆選區；2028 前若重劃將更新。勝率為 20,000 次模擬中綠營勝出的比例。</p>')
        if cands:
            items = "".join(f'<li><b class="{cls(x["party"])}">{E(x["name"])}</b>（{E(PN.get(x["party"], x.get("party_name") or "無黨籍"))}，{x["share"]:.2f}%{"，當選" if x.get("elected") else ""}）：{E("；".join(x.get("points", [])))}</li>' for x in cands)
            srcs = {s["url"]: s for x in cands for s in x.get("sources", []) if s.get("url")}
            b.append(f"<h2>2026 縣市長候選人政見</h2><ul>{items}</ul><ul class=\"src\">" + "".join(f'<li><a href="{E(u)}" rel="nofollow noopener" target="_blank">{E(s.get("publisher", ""))}：{E(s.get("title", ""))}</a></li>' for u, s in list(srcs.items())[:8]) + "</ul>")
        b.append(f'<p><a class="cta" href="../index.html#my={cid}//">查你住的村里 →</a></p>')
        (SITE / "c" / f"{cid}.html").write_text(page(title, desc, "\n".join(b), f"c/{cid}.html"), encoding="utf-8")
        urls.append((f"c/{cid}.html", "weekly"))
    # 縣市索引（主頁底部連結用）
    idx = " ・ ".join(f'<a href="c/{c["id"]}.html">{E(c["name"])}</a>' for c in cs)
    # 英文摘要
    S = LG["seats"]; p = fc["overall_dpp_win_prob"]
    rows = "".join(f'<tr><td>{E(en_label(m))}</td><td>{m["dpp_win_prob"]:.0f}%</td><td>{m["dpp_two_party_median"]:.1f}% ({m["dpp_two_party_p10"]:.1f}–{m["dpp_two_party_p90"]:.1f})</td></tr>' for m in sorted(fc["matchups"], key=lambda m: -m["likelihood"]))
    agg = J("counties")["mayor_aggregate_2026"]
    seats = {}
    for c in cs: seats[c["mayor2026"]["party"]] = seats.get(c["mayor2026"]["party"], 0) + 1
    en = f"""<p class="nav">Taiwan Election Observatory · updated {today} · <a href="index.html">中文完整版</a></p>
<h1>Taiwan 2028 Election Forecast — English Summary</h1>
<p>An independent, daily-updated probabilistic model of Taiwan's January 2028 presidential and legislative elections, built from official Central Election Commission (CEC) results, polling, presidential approval and academic party-identification data. Probabilities are model estimates, not polls.</p>
<div class="kpi"><div><b class="d">{int(p + .5)}%</b><span>Chance President Lai Ching-te (DPP) is re-elected (weighted across matchups)</span></div>
<div><b>{S["DPP"]["median"]:.0f} / {S["KMT"]["median"]:.0f} / {S["TPP"]["median"]:.0f}</b><span>Median Legislative Yuan seats DPP / KMT / TPP (113 total)</span></div>
<div><b>{int(LG["prob"]["dpp_majority"] + .5)}%</b><span>Chance the DPP wins a legislative majority ({LG["majority"]} seats) alone</span></div>
<div><b>{seats.get("DPP", 0)} : {seats.get("KMT", 0)} : {seats.get("IND", 0) + seats.get("TPP", 0)}</b><span>2026 local elections: county/city mayors won by DPP : KMT : others</span></div></div>
<h2>Presidential matchups</h2><p class="hint">Opposition candidates are not yet nominated; each scenario is weighted by its estimated likelihood. Range = 80% interval of the DPP two-party vote.</p>
<div class="wrap"><table><tr><th>Scenario</th><th>Lai win prob.</th><th>DPP two-party vote</th></tr>{rows}</table></div>
<h2>2026 local elections (Nov 28, 2026)</h2><p>Nationwide mayoral vote: DPP {agg["DPP"]:.2f}%, KMT {agg["KMT"]:.2f}%. Village-level results for all races are verified against official CEC totals and downloadable as CSV from the <a href="index.html#method">methods section</a>.</p>
<h2>Method in brief</h2><ol><li>Structural baseline: 2024 presidential vote, with TPP voters split by assumed transfer rates in a joint-ticket scenario.</li><li>Head-to-head polls weighted by pollster accuracy and recency.</li><li>Presidential approval (≈ +0.35 pts vote per approval point above 50%).</li><li>2026 local-election signal (low weight) and NCCU party identification (backtested).</li><li>County lean (PVI) and 73 legislative districts share a common national swing; 20,000 simulations.</li></ol>
<p>Backtest: applying "2024 baseline + uniform swing" to the 2026 mayoral races called {J("backtest")["tests"][0]["headline"].replace("正確", "correctly")} of head-to-head DPP–KMT contests.</p>
<p><a class="cta" href="index.html">Open the full interactive site (Chinese) →</a></p>"""
    (SITE / "en.html").write_text(page("Taiwan 2028 Election Forecast (English summary) | Taiwan Election Observatory",
                                       f"Daily-updated model: Lai Ching-te re-election chance {int(p + .5)}%, projected Legislative Yuan seats DPP {S['DPP']['median']:.0f}, KMT {S['KMT']['median']:.0f}, TPP {S['TPP']['median']:.0f}. Built on official CEC data.",
                                       en, "en.html", lang="en"), encoding="utf-8")
    priv = f"""<p class="nav"><a href="index.html">台灣選舉觀測站</a> › 隱私權政策</p><h1>隱私權政策 Privacy Policy</h1><p class="hint">最後更新：2026-12-02</p>
<h2>我們收集什麼</h2><p>本站是靜態網站，<b>不需要帳號、不使用追蹤或廣告 Cookie、不收集任何個人資料</b>。「我的選區」選擇的縣市與村里只存在你自己的瀏覽器（localStorage），不會傳到任何伺服器。</p>
<h2>主機與紀錄</h2><p>網站由 GitHub Pages 託管；GitHub 可能為安全與營運目的保留一般連線紀錄（如 IP 位址），請參考 <a href="https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement" rel="noopener">GitHub 隱私權聲明</a>。</p>
<h2>Facebook 粉絲專頁</h2><p>本站的 Facebook 應用程式只用於由網站管理者手動確認後，將每日摘要發布到本站自己的粉絲專頁；不讀取、不儲存任何使用者的 Facebook 資料。</p>
<h2>聯絡與刪除</h2><p>本站不持有使用者資料，因此沒有可刪除的個人資料。若有疑問，可透過本站 GitHub 專案的 Issues 聯絡。</p>
<h2>English</h2><p>This is a static website. It requires no account, sets no tracking or advertising cookies and collects no personal data. Your "my district" selection is stored only in your own browser. The site's Facebook app is used solely to publish manually approved daily summaries to the site's own Page and does not access any user data. Hosting is provided by GitHub Pages.</p>"""
    (SITE / "privacy.html").write_text(page("隱私權政策 Privacy Policy｜台灣選舉觀測站", "台灣選舉觀測站不收集個人資料、不使用追蹤 Cookie。", priv, "privacy.html", img=False), encoding="utf-8")
    sm = "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod><changefreq>{f}</changefreq></url>" for u, f in urls)
    (SITE / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n', encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    return idx


if __name__ == "__main__":
    R = pathlib.Path(__file__).resolve().parent.parent
    build(R / "data", R / "site"); print("ok")
