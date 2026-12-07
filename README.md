# 台灣選舉觀測站 — 2028 總統大選預測

**網站：https://taiwan-indie-lab.github.io/taiwan-election-observatory/**（每次 push 到 main 後自動部署）

## 在 GitHub 哪裡找得到（新電腦直接下載執行）
| 內容 | GitHub 專案 | 公開／私人 |
|---|---|---|
| 網站、程式、正式資料（本專案） | https://github.com/taiwan-indie-lab/taiwan-election-observatory | 公開 |
| API 金鑰（.env）、data/inbox 原始資料、Claude 專案筆記 | https://github.com/taiwan-indie-lab/taiwan-election-private | 私人（需有組織權限） |

新電腦（兩個資料夾放在同一層）：
```powershell
gh repo clone taiwan-indie-lab/taiwan-election-observatory "Taiwan politics"
gh repo clone taiwan-indie-lab/taiwan-election-private "Taiwan politics-private"
cd "Taiwan politics-private"; .\sync.ps1 restore
cd "..\Taiwan politics"; python -I scripts/model.py; python -I scripts/build.py
```
排程（Gemini 06:30、Claude 每日 07:30）等其餘步驟見 [docs/new-computer.md](docs/new-computer.md)。

## 檔案結構
```
data/            資料（唯一事實來源，皆為 JSON）
  counties.json    22 縣市：人口、2024 總統、2026 縣市長、議員席次
  polls.json       民調資料庫（滿意度、對決、藍營人選）
  scenarios.json   模型參數與對決情境（可直接改）
  forecast.json    模型輸出（自動產生）
  ai_views.json    Claude / Gemini 觀點與共識（自動產生）
  sources.json     來源清單；schedule.json 更新頻率
  inbox/           Gemini 每日蒐集的原始資料（待 Claude 查證）
scripts/model.py   預測模型（四訊號加權 + 蒙地卡羅 20,000 次）
scripts/build.py   把 data/ 打包成 site/data.js
pipeline/          Gemini × Claude 自動更新流程
site/              靜態網站（可直接丟到 GitHub Pages / Netlify / Cloudflare Pages）
```

## 使用
```powershell
python -I pipeline/run_pipeline.py --offline   # 不呼叫 AI：重算模型 + 打包
python -m http.server 8765 --directory site     # 本機預覽 http://localhost:8765
```

## Gemini × Claude 交握（不需 Claude API 金鑰）
詳見 [HANDSHAKE.md](HANDSHAKE.md)。

| 時間 | 誰 | 做什麼 |
|---|---|---|
| 每天 06:30 | **Gemini**（Windows 工作排程器 → `pipeline/gemini_daily.cmd` → `gemini_collect.py`） | 蒐集新民調／事件（有搜尋額度時），並給出獨立判讀，回應 Claude 的回饋 → `data/inbox/` |
| 每天 07:30 | **Claude**（Claude 桌面 App 排程任務） | 查證 Gemini 資料並自行搜尋 → 更新 `data/` → 重算模型 → 重建網站 → 寫回饋 `data/outbox/` 與日誌 `data/journal/` → git push |

Gemini 端需要環境變數 `GEMINI_API_KEY`（Google AI Studio 免費金鑰即可；搜尋接地需付費額度，沒有時自動降級為只做獨立判讀）。
`pipeline/claude_review.py` 是 Claude API 版的備用方案，日常流程不使用。

## 模型（v1.6）
- **民調機構評分**（`data/pollster_track.json`）：以 2026 九合一選前六週民調對照實際結果，替 20 家機構評等（A–D）；2028 民調依評分加權、修正系統性偏差。
- **預測登記簿**（`data/forecast_registry.json`、`scripts/registry.py`）：Claude 模型、Claude 判讀、Gemini 的 2028 預測每週留存，開票後與民調機構同一標準計分。
- **立委選舉**（`scripts/legislative.py`、`data/legislative.json`）：與總統共用同一套全國擺盪的聯合模擬；區域 73 席以 2024 各選區「整合口徑」綠營二黨得票＋擺盪＋縣市／選區誤差（以 2024 重現校準）、不分區 34 席（5% 門檻、最大餘數法）、原住民 6 席；輸出國會過半機率與總統×國會組合。
- **候選人登錄檔**（`data/candidates.json`）：對決情境由各黨人選狀態自動產生；某黨正式提名後其他人自動歸零，藍白合狀態決定「藍白合／三腳督」比重。每日任務依政黨公告或兩家以上媒體更新。
- **全國**：結構基本盤、對決民調、執政滿意度、2026 地方選舉四訊號加權 → 蒙地卡羅 20,000 次
- **縣市**：2024 總統 PVI ×60% + 2026 縣市長二黨得票差 ×25% + 2026 議會綠藍席次比 ×15%，選舉人數依投票率調整，並計算「戰場指數」
- **全層級**：縣市傾向改由 2024 總統 ×45%、2026 議員政黨得票（中選會）×30%、縣市長 ×15%、基層掛牌席次（鄉鎮市長、代表、村里長）×10% 組成
- **選民結構**：年齡層投票傾向（校正到 2024 實際）、2024→2028 世代替換、縣市迴歸（高齡、客家、原住民、南部、金馬；R²≈0.93）與「超額表現」
- **校準**：民調／預測機構的選前預測 vs 實際結果建檔於 `data/pollster_track.json`（例如 TPOC 2026 六都：猜中 4/6，平均誤差 2.98 點）

## 待補資料
- ~~2024 縣市層級得票~~ 已改用中選會結果（2026-11-29）
- 鄉鎮市長、村里長：已匯入政黨總數；逐筆（各村里）結果待匯入
- 雲林、花蓮驗票結果；中選會 12/4 正式公告

## 安裝成 App
網站是 PWA：iPhone 用 Safari「分享 → 加入主畫面」、Android／電腦用 Chrome 或 Edge 的「安裝」即可，有圖示、全螢幕、可離線看最後一次載入的內容。網頁右上角也有「下載 App」按鈕。
