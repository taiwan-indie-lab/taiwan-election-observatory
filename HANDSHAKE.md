# Gemini × Claude 交握協定

兩個 AI 只透過**本資料夾內的檔案**溝通，不需要任何 API 金鑰。

```
06:00  Gemini（Antigravity Automations 排程，Google 帳號、可上網搜尋；提示見 automation/gemini-antigravity-prompt.md）
06:30  備援：Windows 工作排程器 TaiwanElection-Gemini 執行 pipeline/gemini_daily.cmd → gemini_collect.py（API；當天已有 Antigravity 檔就略過）
         讀：data/outbox/claude_to_gemini.md（Claude 昨天的回饋）
             data/polls.json、data/counties.json（目前資料庫）
         寫：data/inbox/gemini_YYYYMMDD.json
07:30  Claude（Claude 桌面 App 排程任務 taiwan-election-daily）
         讀：data/inbox/ 最新一份 Gemini 檔、data/journal/ 近期筆記
         做：逐筆查證 → 更新 data/*.json → python -I scripts/model.py → python -I scripts/build.py
         寫：data/outbox/claude_to_gemini.md（給 Gemini 的回饋）
             data/journal/YYYY-MM-DD.md（當日預測紀錄與學到的事）
             data/inbox/processed/（處理完的 Gemini 檔移到這裡）
```

## 分工
| | Gemini | Claude |
|---|---|---|
| 角色 | 蒐集者 + 第二意見 | 查證者 + 資料庫管理者 + 主分析 |
| 可以寫的檔案 | 只有 `data/inbox/`（Antigravity 或 gemini_collect.py 寫入） | `data/`、`site/data.js` |
| 不可以做 | 修改資料庫、網站 | 未經查證就把數字寫進資料庫 |

## Gemini 輸出格式（data/inbox/gemini_YYYYMMDD.json）
```json
{
  "new_polls": [{"pollster":"","commissioned_by":"","field_start":"YYYY-MM-DD","field_end":"YYYY-MM-DD","n":0,
                 "method":"","type":"approval|head_to_head|kmt_primary|party_id","question":"","results":{"選項":0.0},"url":""}],
  "events":    [{"date":"YYYY-MM-DD","title":"","why_it_matters":"","url":""}],
  "analyses":  [{"source":"","category":"thinktank|foreign|media|academic","title":"","stance":"","url":""}],
  "gemini_view": {"probability_dpp":0.0,"headline":"","points":[{"title":"","body":""}],"key_uncertainties":[""]},
  "reply_to_claude": "對 Claude 回饋的回應（同意／反駁與理由）",
  "_meta": {"collected":"","since":"","mode":"antigravity 或 api","model":"實際執行的模型名稱（網站照此顯示第二意見 AI 的名稱）"}
}
```

## Claude 查證規則
1. 每筆民調都要找到原始報導；機構、調查期間、樣本數、數字有一項對不上就剔除，並在回饋中說明。
2. 只有通過查證的民調才寫進 `data/polls.json`（標 `verified: true`）。
3. Gemini 的判讀如果有事實或邏輯錯誤，寫進 `data/ai_views.json` 的 `consensus.disagreements`，並在回饋中指出。
4. 兩邊勝率差距 ≥10 個百分點時標示「分歧」。
5. 投票日前 10 天（民調封關期）停止更新民調區塊。
6. 獨立性：claude_to_gemini.md 不寫 Claude 的勝率或判讀，只寫查證結果與待查項目；第二意見 AI 先獨立給數字，才有交叉驗證的意義。

## 候選人與提名（data/candidates.json）
- 模型由登錄檔**自動產生對決情境**：每黨可能人選依 prior 正規化；某黨出現 nominee（正式提名）後，同黨其他人自動歸零；藍白合依 coalition.status / unified_prob 決定「藍白合」與「三腳督」情境的比重。
- 只有 Claude 端可以改登錄檔；狀態變更需政黨正式公告或兩家以上可靠媒體，並在 history 記錄來源。
- Gemini 蒐集時請特別回報：表態參選、退選、初選規則與日期、藍白合協商進度。

## 學習（不是重新訓練模型）
- `data/journal/`：每天記錄預測數字、變動原因、查證中發現的錯誤類型。
- Claude 每次執行前先讀最近 7 天的 journal，避免重複犯錯，也追蹤 Gemini 常見的錯誤。
- 2028 年開票後，用 journal 回頭檢驗預測準確度（校準分析）。
