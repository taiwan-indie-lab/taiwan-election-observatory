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

## 2. API 金鑰（.env，不在 GitHub）
- 從舊電腦把專案資料夾裡的 `.env` 複製過來（用隨身碟或自己的雲端，不要貼到聊天或 GitHub）。
- 或照 `.env` 的格式重新填：`GEMINI_API_KEY`、`GEMINI_MODELS`。

## 3. 還原原始抓取資料（要重算各里得票時才需要）
```powershell
python -I -c "import gzip,shutil,pathlib; d=pathlib.Path('data/inbox/cec26'); d.mkdir(parents=True,exist_ok=True); [shutil.copyfileobj(gzip.open(f),open(d/f.name[:-3],'wb')) for f in pathlib.Path('data/archive/cec26').glob('*.gz')]"
```
村里界線檔：從 data.gov.tw/dataset/7438 下載「村里界圖（TWD97經緯度）」zip，解壓到 data/inbox/nlsc/ex/，再執行
`python -I scripts/shp_to_topo.py data/inbox/nlsc/villages_1151126.json data/inbox/nlsc/ex/VILLAGE_NLSC_1151126.shp data/inbox/nlsc/ex/Village_Sanhe.shp`。

## 4. Gemini 每日蒐集（Windows 工作排程器）
舊電腦的工作名稱是 `TaiwanElection-Gemini`，每天 06:30 執行 `pipeline\gemini_daily.cmd`。在新電腦用 PowerShell（在專案資料夾執行）：
```powershell
schtasks /Create /TN "TaiwanElection-Gemini" /TR "\"$PWD\pipeline\gemini_daily.cmd\"" /SC DAILY /ST 06:30
```

## 5. Claude 每日更新（Claude 桌面版排程任務）
1. 安裝 Claude 桌面版並登入，打開這個專案資料夾。
2. 請 Claude：「照 automation/taiwan-election-daily.SKILL.md 建立每天 07:30 的排程任務」。
3. 該檔案裡的「本 repo 的資料夾」就是新電腦上的專案路徑。

## 6. 確認
- `python -I scripts/model.py` 與 `python -I scripts/build.py` 能跑完。
- 隔天早上檢查 GitHub 上有沒有出現「daily update」提交、網站「最後更新」時間有沒有變。
- 舊電腦的兩個排程（Windows 的 TaiwanElection-Gemini、Claude 的每日任務）確認新電腦正常後再停用，避免兩台同時更新。
