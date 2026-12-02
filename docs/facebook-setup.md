# Facebook 粉絲專頁自動發文：設定步驟

整個流程**不需要也不要提供 Facebook 密碼**。網站用「粉絲專頁權杖」發文，權杖可隨時撤銷。

## 運作方式

1. 每天網站更新時，程式產生貼文草稿 `data/outbox/fb_post.txt`（在 GitHub 上可直接看、也可修改）和分享圖卡 `site/og.png`（勝率與席次的圖片）。發文時會以「圖片＋文字」的形式發出，觸及率比純連結貼文高。
2. 你看過草稿後，到 GitHub → **Actions** →「**Post to Facebook**」→ **Run workflow**，在確認欄輸入 `yes`，才會發到粉絲專頁。手機上的 GitHub App 也能操作。
3. 試用一兩週、確認內容沒問題後，可以改成每天自動發（再跟 Claude 說即可）。

## 一次性設定（約 15 分鐘）

### 1. 建立粉絲專頁
- 到 <https://www.facebook.com/pages/create> 建立專頁，名稱例如「台灣選舉觀測站」。
- 專頁上顯示的是專頁名稱，不會顯示管理者是誰；但專頁需要掛在一個個人帳號底下管理，Meta 內部知道擁有者。

### 2. 建立 Meta 應用程式
- 到 <https://developers.facebook.com/> →「我的應用程式」→「建立應用程式」。
- 用途選與「管理粉絲專頁／商業」相關的類型（畫面選項會隨 Meta 更新而變動，選最接近的即可）。

### 3. 取得「長期」粉絲專頁權杖
1. 打開 **Graph API 測試工具**（Graph API Explorer），右上選剛建立的應用程式。
2. 「權限」勾選：`pages_show_list`、`pages_manage_posts`、`pages_read_engagement`，按「產生存取權杖」並同意。
3. 打開 **存取權杖偵錯工具**（Access Token Debugger），貼上剛剛的權杖 → 按「延長存取權杖」（Extend Access Token），取得長期使用者權杖。
4. 回到 Graph API 測試工具，換成這個長期權杖，查詢 `me/accounts`。結果裡你的專頁會有：
   - `id` → 這是 **FB_PAGE_ID**
   - `access_token` → 這是 **FB_PAGE_TOKEN**（用長期使用者權杖換到的專頁權杖不會過期）

### 4. 存到 GitHub 加密設定（不要貼在聊天或任何檔案裡）
- GitHub repo → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**
- 新增兩個：`FB_PAGE_ID`、`FB_PAGE_TOKEN`

### 5. 測試
- Actions →「Post to Facebook」→ Run workflow → 輸入 `yes`。
- 若專頁看不到貼文：應用程式在「開發模式」時，貼文可能只有應用程式管理員看得到；需把應用程式切換為「上線（Live）」模式，Meta 會要求填一個隱私權政策網址，請填：<https://taiwan-indie-lab.github.io/taiwan-election-observatory/privacy.html>。

## 停用
- Facebook →「設定與隱私」→「商業整合」移除應用程式，或在 Meta 開發者後台刪除應用程式；權杖立即失效。
- 也可直接刪除 GitHub 上的 `FB_PAGE_TOKEN`。
