# 台灣選舉觀測站：維護須知（給 Claude）

客觀、每日更新的公開選舉預測網站。網站：https://taiwan-indie-lab.github.io/taiwan-election-observatory/
回覆使用者一律用繁體中文。換新電腦的步驟見 docs/new-computer.md。

## 原則
- 只收有出處的事實；AI 分析要和事實分開標示；不可捏造。民調要找到原始報導、核對機構、期間、樣本、數字才收錄。
- 選舉資料只用官方來源：中選會 2026 開票網站（vote.cec.gov.tw/2026-local）、中選會選舉資料庫 votedata、內政部戶政司 ODRP014/018、國土測繪中心村里界。
- git 身分固定為 "Taiwan Indie Lab" / taiwan-indie-lab@users.noreply.github.com，不要顯示站長個人帳號。
- `.env`（API 金鑰）絕不提交到這個公開 repo；金鑰與 data/inbox 備份在私人 repo taiwan-indie-lab/taiwan-election-private（sync.ps1）。Facebook 金鑰只放 GitHub Secrets；不要自動觸發 Facebook 發文 workflow。
- 每日流程不呼叫 Claude API（成本）；下載檔案前要先問站長。
- 顯示用百分比四捨五入用 `int(x + 0.5)`，不要用 Python round（銀行家捨入）。

## 資料流程
- `data/*.json` 是唯一真實來源；`python -I scripts/build.py` 產生 site/data.js、data-detail.js，並重建回測、CSV 開放資料、縣市頁、og.png。
- 模型：`python -I scripts/model.py` → data/forecast.json。對決情境由 data/candidates.json 自動產生，不要手改 scenarios.json 的 matchups。
- build.py 也會更新 data/forecast_history.json（每日走勢，model.py 用前一天那筆拆解「今天為什麼變」）與 data/poll_calendar.json 的 status（定期民調逾期提醒）；走勢補建用 `python -I scripts/history.py --backfill`。
- 滿意度民調要填 metric_type（governance／personal）；機構偏差由 model.py 自動估計，不要手動換算。
- 每日任務的完整說明：automation/taiwan-election-daily.SKILL.md。

## 各里得票（2026）
- 順序：fetch_village_votes_2026.py → agg_village_votes_2026.py（各區加總須等於官方數字）→ `merge_village_votes.py data/inbox/cec26/village_votes_VERIFIED.json` → `make_villages.py data/inbox/nlsc/villages_1151126.json` → make_legis_2026mayor.py → build.py。
- **merge_village_votes.py 與 make_villages.py 一定要帶檔案參數**，沒帶參數會清空 data/village_votes.json。
- 中選會網站過載時會回首頁，抓取一定要檢查內容並重試；不要同時跑多個抓取程式。
- 六都用各村里 _PS.json 對應投開票所；其他 16 縣市用 2024 村里順序＋2026 各村里所數重建，只在所數加總完全相符時採用。連江縣一所服務多村，無法對應。
- 原始抓取資料（data/inbox 不進 git）壓縮備份在 data/archive/cec26/*.gz。

## 村里地圖
- 邊界：國土測繪中心村里界圖（data.gov.tw/dataset/7438，1151126 版）→ `scripts/shp_to_topo.py` → data/inbox/nlsc/villages_1151126.json → make_villages.py。

## 來源網址
- 每週日 `python -I scripts/check_links.py` 與 `python -I scripts/check_cec.py`（中選會 2026 投開票所資料是否上架；開票網站 12/2 起 404，不要每天測）；kind="blocked"（403/429/憑證）多半是網站擋程式，不是失效。
