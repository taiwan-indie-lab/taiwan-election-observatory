# 換新電腦：搬移步驟

網站、程式、資料都在 GitHub 上。以下是不在 GitHub、要在新電腦重新設定的東西。

## 1. 下載專案
1. 安裝 Git、Python 3（勾選加入 PATH）、GitHub CLI（gh），並用 `gh auth login` 登入有 taiwan-indie-lab 權限的帳號。
2. 下載專案：
   ```powershell
   gh repo clone taiwan-indie-lab/taiwan-election-observatory "$HOME\Desktop\Taiwan politics"
   ```
3. 在專案資料夾設定提交身分（不要用個人帳號名稱）：
   ```powershell
   git config user.name "Taiwan Indie Lab"
   git config user.email "taiwan-indie-lab@users.noreply.github.com"
   ```

## 2. 金鑰與原始資料（私人 repo）
API 金鑰（.env）、data/inbox 原始資料、Claude 的專案筆記放在**私人** repo `taiwan-indie-lab/taiwan-election-private`（只有有權限的帳號看得到，不要改成公開）。
```powershell
gh repo clone taiwan-indie-lab/taiwan-election-private "$HOME\Desktop\Taiwan politics-private"
cd "$HOME\Desktop\Taiwan politics-private"
.\sync.ps1 restore
```
兩個資料夾要放在同一層（例如都在桌面）；不同層時加 `-Project "專案路徑"`。
之後舊電腦有新資料或換金鑰：在私人資料夾執行 `.\sync.ps1 save`；另一台 `git pull` 後再 `.\sync.ps1 restore`。

## 3. Gemini 每日蒐集（Windows 工作排程器）
舊電腦的工作名稱是 `TaiwanElection-Gemini`，每天 06:30 執行 `pipeline\gemini_daily.cmd`（金鑰從專案的 .env 讀取，不必再設 Windows 環境變數）。在新電腦用 PowerShell（在專案資料夾執行）：
```powershell
schtasks /Create /TN "TaiwanElection-Gemini" /TR "\"$PWD\pipeline\gemini_daily.cmd\"" /SC DAILY /ST 06:30
```

## 3b. Gemini 每日蒐集（Antigravity Automations，06:00）
Antigravity 用 Google 帳號登入、可以上網搜尋，不受 API 免費額度 429 限制。設定檔放在 `%USERPROFILE%\.gemini\config\sidecars	aiwan-election-gemini\sidecar.json`，排程 `CRON_TZ=Asia/Taipei 0 6 * * *`，提示內容是 automation/gemini-antigravity-prompt.md（路徑改成新電腦的專案路徑）。建好後要在 Antigravity 的 Automations 頁面把「台灣選舉觀測站 Gemini 每日蒐集」打開。
它會寫 data/inbox/gemini_YYYYMMDD.json（_meta.mode = "antigravity"）；06:30 的 Windows 排程看到這份檔案就自動略過，沒有時才用 API 補上。

## 4. Claude 每日更新（Claude 桌面版排程任務）
1. 安裝 Claude 桌面版並登入，打開這個專案資料夾。
2. 請 Claude：「照 automation/taiwan-election-daily.SKILL.md 建立每天 07:30 的排程任務」。
3. 該檔案裡的「本 repo 的資料夾」就是新電腦上的專案路徑。

## 5. 確認
- `python -I scripts/model.py` 與 `python -I scripts/build.py` 能跑完。
- 隔天早上檢查 GitHub 上有沒有出現「daily update」提交、網站「最後更新」時間有沒有變。
- 舊電腦的兩個排程（Windows 的 TaiwanElection-Gemini、Claude 的每日任務）確認新電腦正常後再停用，避免兩台同時更新。
