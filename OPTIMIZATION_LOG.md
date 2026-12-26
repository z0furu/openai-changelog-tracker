# OpenAI Changelog 每日網頁優化紀錄

本檔案由「OpenAI Changelog 每日網頁優化」自動化任務維護，記錄每天新增或優化的網頁功能，避免重複實作並追蹤演進歷程。

---

## 2026-12-23 — 品牌識別一致性修復、社群分享預覽與 Codex 額度重置儀表板

- **優化內容**：
  1. **品牌識別修正**：將頂部導覽列 `.brand-mark` 殘留的橘色漸層改為與全站一致的 OpenAI 翡翠綠漸層（`#10a37f → #0a775b`），並修正深淺色切換按鈕提示文字。
  2. **Favicon 與社群預覽標籤**：新增翡翠綠六角圖示 SVG Favicon、`theme-color` 與 Open Graph / Twitter Card meta 標籤，改善分享至 Telegram / LINE / X 時的預覽卡片。
  3. **Codex 額度重置狀態儀表板**：切換至「額度重置」分頁時，於頂部自動顯示專屬統計儀表板卡片，呈現累計重置次數、距上次重置天數與歷史平均間隔的視覺進度條、預告重置狀態，以及最新官方貼文摘錄與連結。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：`node --check` 通過內嵌 `<script>` 語法檢查，無錯誤。

---

## 2026-12-24 — 展開卡片結構化 Markdown 排版與巢狀清單渲染

- **優化內容**：
  1. **內文安全行內格式解析（`formatInlineRichText`）**：先行跳脫 HTML，再以 token 化安全解析 `` `行內程式碼` `` 與 `**粗體**`，避免程式碼區塊內的星號被誤解析，同時修正卡片預覽摘要（`.card-preview`）中殘留的 `**` 符號。
  2. **結構化區塊與巢狀清單解析（`formatRichBlock`）**：取代原本將展開卡片四大區塊以純文字 `white-space: pre-line` 輸出的做法，改以語意化 HTML 渲染段落、項目符號清單（`<ul>`）、編號清單（`<ol>`）、多層巢狀子清單，以及獨立粗體小標（如「新功能」、「錯誤修正」、「文件」、「維護（Chores）」）。
  3. **品牌一致性細節樣式**：為 `.detail-subhead` 加入翡翠綠淡底膠囊標籤樣式，並讓清單標記（`::marker`）沿用 `--accent` 強調色，提升淺色與深色主題下的掃讀層次與無障礙語意。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：`node --check` 通過內嵌 `<script>` 語法檢查；以 `data.json` 全部 68 則（272 個欄位）實測渲染，共轉換 228 個項目清單、20 個編號清單、18 個巢狀子清單與 101 個小標，殘留 `**` 為 0、標籤失衡數為 0，XSS 跳脫與巢狀 `**bold \`code\`**` 邊界測試全數通過。

---

## 2026-12-25 — 搜尋關鍵字螢光標示、隱藏欄位命中提示與 `/` 快速聚焦快捷鍵

- **優化內容**：
  1. **安全搜尋關鍵字螢光標示（`highlightPlainText`、`escapeRegExp`、`formatInlineRichText`）**：在跳脫 HTML 之前針對原始純文字與 token 化後的行內區塊（標題、摘要、展開四大區塊、`inline-code`、`strong`、小標與標籤）進行不分大小寫的字面關鍵字比對，並以 `<mark class="search-mark">` 高對比螢光標示（淺色暖黃底深褐字、深色半透明琥珀底淺黃字），完全避開 HTML 標籤、實體（如 `&amp;`）與 `\u0000CODE\u0000` 佔位符誤匹配及 XSS 風險。
  2. **隱藏欄位命中提示（`getSearchMatchedFields`）與搜尋摘要**：搜尋時於結果列顯示「搜尋「關鍵字」・顯示 N / 總數 則更新」，並在尚未展開的卡片中自動提示命中的明細欄位（如「運作機制」、「適用方案」、「啟用方式」、「標籤」；精簡列表檢視下若命中摘要亦會顯示「核心摘要」），卡片展開後提示自動隱藏以聚焦內文螢光標示。
  3. **鍵盤搜尋快捷鍵（`/` 與 `Esc`）**：新增全域 `/` 快速聚焦並選取搜尋欄（避開輸入框與已開啟彈窗），以及在搜尋欄聚焦時按 `Esc` 依序執行「清空關鍵字」與「失焦」，並更新搜尋欄 `title` 操作提示。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：`node --check` 通過內嵌 `<script>` 語法檢查；以 `data.json` 全部 68 則（標題與 272 個欄位）針對 17 組測試關鍵字（含 `MCP`、`--effort`、`0.180.0`、`CODE`、`0`、`amp`、`strong`、`span`、`class`、`新功能`、`<` 等）實測，標籤失衡數為 0、佔位符外洩為 0、`amp`/`strong`/`span`/`class` 零誤標，巢狀 ``**bold `code` test**``、token 碰撞與 XSS（`<img src=x onerror=alert(1)>`）邊界測試全數通過。

---

## 2026-12-26 — 修復 Codex 額度重置預告顯示並新增 UTC+8 倒數與狀態視覺

- **優化內容**：
  1. **修復 `[object Object]` 顯示缺陷與結構化解析（`parseScheduledReset`、`formatResetTypeLabel`）**：`data.json` 的 `reset_stats.scheduled_reset` 實際為物件結構（含 `reset_type`、`announced_at`、`scheduled_for`、`text`、`url`），原 `String(rs.scheduled_reset)` 會直接顯示 `[object Object]`。改為安全解析物件、字串與空值三種情況，正確呈現重置類型（`一般重置`／`預存重置`）、排定時間與語意化 `<time datetime>` 標籤；若預告公告與最新公告為不同貼文，會自動顯示獨立的預告區塊，相同時則避免重複渲染。
  2. **統一 UTC+8 時區與相對倒數（`formatTaipeiDateTime`、`formatResetCountdown`）**：將「下次預告重置」與「最近一次重置」統一以 UTC+8 換算顯示（如 `12/27 08:00 UTC+8`、`12/26 06:49・一般重置`），修正原本 UTC 日期比卡片早一天的落差，並依目前時間自動計算倒數文字（如「約 22 小時後」、「約 3 小時 15 分後」、「預計時間已到・待同步確認」）。
  3. **狀態視覺層次與連結安全驗證（`safeExternalUrl`）**：為進行中預告加上呼吸圓點徽章與暖色強調卡片邊框，到期時切換為翡翠綠「預告時間已到」徽章，無預告時以柔和灰字顯示「目前無預告」；所有外部連結皆驗證 `http(s)://` 協定以防範 `javascript:` 等非安全 URL，數值套用 `tabular-nums` 並移除行內樣式。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：`vm.Script` 與 `node --check` 通過內嵌 `<script>` 語法檢查；以今日實際 `data.json`（含 `scheduled_reset` 物件）及 12 組邊界案例（22 小時／3 小時 15 分／20 分鐘／2 天 2 小時倒數、到期狀態、`null`、純文字 XSS、獨立預告貼文、`javascript:` 連結過濾、缺時間欄位與非重置分頁）實測全數通過。
