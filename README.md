# 科管系「學術研究成果」自動更新頁

只做「學術研究成果」這一頁。九宮格、個人頁其他內容仍然放在學校 CMS，不用動。
**每週一早上 4 點，自動去學校研究成果資料庫（eRes）抓最新資料，重新產生每位老師的成果頁**，放在 GitHub Pages。
頁面只有 HTML 和 CSS，沒有 script，不受學校防火牆影響。

**網址格式：統一網址／老師代號**。老師代號就是研究成果資料庫的代碼（`teachers.yml` 的 `eres`），例如
`https://<帳號>.github.io/<專案名稱>/A0913` 是李振宇老師的學術研究成果。
- 網址結尾有沒有 `/` 都可以；小寫（`/a0913`）會自動轉到正確網址。
- 打錯代號會看到「找不到這位老師的成果頁」，並可回到網址清單。
- 統一網址本身（不加代號）是所有老師的網址清單，可直接複製。

---

## 一、第一次設定（約 20 分鐘）

1. **註冊 GitHub 帳號**：請用系辦共用信箱，不要用個人信箱（換人時才不會卡住）。
2. **建立專案**：右上角「+」→ New repository → 名稱例如 `dtm-pubs` → 選 **Public** → Create。
3. **上傳檔案**：把這個資料夾裡的所有檔案和資料夾上傳（Add file → Upload files，整個拖進去）。
   - `.github` 是隱藏資料夾，可能拖不進去。這時改用：Add file → **Create new file**，
     檔名欄輸入 `.github/workflows/build.yml`（打斜線會自動建資料夾），
     再把本專案裡 `build.yml` 的內容整份貼上，按 Commit。
4. **開啟 Pages**：Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。
5. **第一次執行**：上方 Actions 分頁 → 左邊點 `build-and-deploy` → Run workflow。等 1～2 分鐘出現綠色勾勾。
   - 若出現權限錯誤：Settings → Actions → General → Workflow permissions → 選 **Read and write permissions** → Save，再重跑一次。
6. **取得網址**：`https://<帳號>.github.io/<專案名稱>/`，打開首頁就能看到每位老師的網址。

---

## 二、接到學校 CMS

在每位老師的個人頁，把「學術研究成果」按鈕（或文字）的連結，從 eRes 的網址換成「統一網址／老師代號」。
點下去就直接跳到 GitHub 上的成果頁。建議設成「另開新視窗」。
成果頁左上角有「← 回○○○老師個人頁」，讀者可以回來。

### 想改成學校的網址（選用）

目前網址是 `帳號.github.io/專案名稱`。若希望是學校網域（例如 `pubs.○○○.ncyu.edu.tw`）：
1. 請電算中心把該子網域用 CNAME 指向 `<帳號>.github.io`。
2. GitHub：Settings → Pages → Custom domain 填入該網域，勾選 Enforce HTTPS。
3. 把 `teachers.yml` 的 `public_url:` 填成同一個網址（有結尾斜線），網址清單才會顯示新網址。
老師代號的路徑不變，所以 CMS 裡貼好的連結只要換掉前面的統一網址部分。

---

## 三、日常維護

| 想做什麼 | 怎麼做 |
|---|---|
| 立刻更新研究成果 | Actions → build-and-deploy → Run workflow |
| 新增老師（新增後就多一個 `/代號` 網址）、改職稱、改「回個人頁」連結 | 點 `teachers.yml` → 右上鉛筆 → 修改 → Commit changes，約 1 分鐘後更新 |
| 更正某位老師的 eRes 代碼 | 同上，改 `eres:` 那一欄 |

頁面上研究計畫只顯示名稱與日期，**不顯示經費，也會自動去掉「指導學生」姓名**。

---

## 四、出問題時

- **Actions 出現紅色叉叉**：點進去看紀錄。
  - 單一老師抓不到：網站沿用上次的資料，頁面標示「本次更新失敗，顯示上次資料」。
  - 全部老師都抓不到：本次不發布，網站維持舊版（可能是 eRes 無法連線或改版）。
- **eRes 改版面**：找人調整 `build.py` 裡的 `SCHEMA`（欄位名稱），或把錯誤紀錄貼給 Claude 協助。
- **排程停了**：公開專案若 60 天完全沒有活動，GitHub 會停用排程並寄信通知，登入後按 Enable 即可。

---

## 五、待確認

- 李俊彥的 `page_url`（nodeId 64102）來自交接檔的首頁卡片，請確認是否正確。
- 陳鈺淳沒有 CMS 個人頁，成果頁的返回連結會改為回系網首頁。

---

## 六、交接資訊（請填寫）

- GitHub 帳號／信箱：
- 專案名稱：
- 網站網址：
- 負責人：
