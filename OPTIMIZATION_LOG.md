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

---

## 2026-12-27 — 新增 Codex CLI 發行總覽儀表板、一鍵複製升級指令與版本快速跳轉

- **優化內容**：
  1. **語意化版本排序與發行總覽儀表板（`normalizeCliVersion`、`parseCliSemver`、`compareCliItemsDesc`、`formatCliReleaseAge`、`renderCliDashboard`）**：切換至「Codex CLI」分頁時，於頂部顯示沿用 `--src-cli-*` 靛藍配色（支援淺色／深色主題與行動版單欄自適應）的專屬儀表板卡片，呈現最新發行版本與 UTC+8 相對發布天數、累計收錄版本數與版本區間，以及平均更新節奏；並修正同日發行版本（如 `0.177.0` 與 `0.176.1`）以語意化版本正確排序。
  2. **互動式升級／驗證指令列與偏好記憶（`CLI_COMMANDS`、`initCliInstallManager`）**：內建 `npm`（`npm install -g @openai/codex@latest`）、`Homebrew`（`brew upgrade codex`）與 `驗證版本`（`codex --version`）切換按鈕（記憶於 `localStorage`，支援原地更新指令文字與 `aria-pressed` 狀態），並整合既有 `copyTextToClipboard` 實作一鍵複製與勾選回饋 Toast。
  3. **近期版本快速跳轉膠囊（`jumpToCliCard`）**：列出最新 6 個版本的快速跳轉按鈕，點擊時若目標卡片被搜尋、日期或標籤篩選隱藏會自動清除衝突條件（保留「Codex CLI」分頁），並展開卡片、平滑捲動至 `scroll-margin-top` 安全位置且觸發短暫聚焦框閃爍（遵循 `prefers-reduced-motion`）。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：`vm.Script` 與 `node --check` 通過內嵌 `<script>` 語法檢查；`<style>` 大括號成對平衡（572／572）且儀表板 HTML 標籤零失衡；以今日實際 `data.json`（15 則 CLI 發行紀錄，正確排序 `v0.180.0`～`v0.169.1`、`0.177.0` 先於 `0.176.1`、跨度 36 天、平均 `2.6 天 / 版`、`4 天前`）、3 種指令切換、無效 `localStorage` 回退、非 CLI 分頁／分享檢視隱藏、0／1 筆資料、預發布版比較、XSS 標題跳脫與 `jumpToCliCard` 雙路徑（清除篩選與原地展開）實測全數通過。

---

## 2026-12-28 — 新增鍵盤閱讀導覽（`j`/`k`/`x`/`f`/`c`/`o`）與快捷鍵說明彈窗（`?`）

- **優化內容**：
  1. **視窗感知卡片鍵盤導覽（`moveKbCardFocus`、`syncKbCardFocusClass`、`clearKbCardFocus`、`toggleCardExpandedByElement`）**：新增 `j`／`k` 依視窗位置選取下一則／上一則卡片並同步焦點至 `.card-header`（遵循 `prefers-reduced-motion` 與 `scroll-margin-top` 安全邊界），搭配翡翠綠外框 `.is-kb-focused` 與滑鼠點擊自動解除外框的互動細節；並重構展開／收合邏輯為共用函式，讓 `x` 鍵與滑鼠點擊保持狀態一致（`aria-expanded` 與網址深層連結同步）。
  2. **單鍵快速操作與中文輸入法防護（`isEditableTarget`、`hasBlockingOverlay`）**：針對目前選取的卡片支援 `f` 收藏／取消收藏、`c` 複製分享連結（偵測反白選取文字時自動讓位）與 `o` 以 `safeExternalUrl` 安全開啟官方原文（過濾非 `http(s)://` 連結）；全域加入 `e.isComposing` 與 `keyCode === 229` 組字防護，避免注音／倉頡等輸入法與輸入框、彈窗狀態衝突，並將 `Esc` 優先序整合為「關閉視窗 → 清空／失焦搜尋欄 → 取消卡片選取」。
  3. **快捷鍵說明彈窗（`#shortcutsOverlay`、`initShortcutsModal`）**：於桌機版工具列新增 `?` 按鈕（行動版 `<= 680px` 自動隱藏維持版面簡潔），並支援按 `?` 或於 `⌘K` 指令面板搜尋「快捷鍵」開啟／關閉雙欄式說明視窗；開啟與關閉時會自動避開與 `⌘K` 彈窗堆疊，並還原關閉前焦點。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：靜態 HTML ID 無重複（74 個唯一 ID）、`<style>` 大括號成對平衡（595／595）、`node --check` 與 `vm.Script` 通過內嵌 `<script>` 語法檢查；並以 Node `vm` 搭配實際 `data.json` 完成 17 項功能與邊界測試（`j`/`k` 視窗選取與邊界夾限、`x` 展開收合、`f` 收藏寫入、`o` 安全開啟與 `javascript:` 攔截、`c` 複製與文字選取讓位、`isComposing` 組字阻擋、輸入框隔離、`?` 開啟與焦點還原、`⌘K` 互斥切換、`Esc` 優先序、指令面板整合、`pointerdown` 清除外框、CapsLock 大寫 `J` 與背景點擊關閉），全數通過。

---

## 2026-12-29 — 新增卡片一鍵複製 Markdown 摘要與 `m` 鍵盤快捷鍵

- **優化內容**：
  1. **結構化 Markdown 摘要產生器（`buildItemMarkdown`）**：保留 `data.json` 原生項目清單、巢狀子清單與行內程式碼語法，依序輸出標題、日期、來源、狀態、版本（避免重複 `v` 前綴）、作者、標籤（自動以動態長度反引號安全跳脫含 `` ` `` 的標籤）、官方原文連結（經 `safeExternalUrl` 過濾非 `http(s)://` 協定）與中文摘要頁深層連結（僅在 `http(s):` 協定下附加，避免本機 `file://` 路徑外洩），並自動正規化 CRLF 與略過空白段落，方便直接貼至 Notion、HackMD、GitHub、Slack 或筆記工具。
  2. **卡片頁尾複製按鈕與回饋動畫（`copyCardMarkdown`）**：於每張卡片展開頁尾 `.card-footer-actions` 新增沿用既有 `.share-card-btn` 樣式與 `#238` 彈跳勾選動畫的「複製 Markdown」按鈕（支援行動版自動換行），整合 `copyTextToClipboard` 與 Toast 通知，並妥善處理短時間連點時的計時器重置與原圖示／文字還原。
  3. **鍵盤快捷鍵 `m` 與說明同步**：沿用既有 `j`/`k`/`x`/`f`/`c`/`o` 導覽機制與輸入框、彈窗及輸入法組字防護，支援對目前選取卡片按 `m` 直接複製 Markdown 摘要，並同步補入 `#shortcutsOverlay` 快捷鍵說明彈窗。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：靜態 HTML ID 無重複（74 個唯一 ID）、`<style>` 大括號成對平衡（595／595）、`node --check` 與 `vm.Script` 通過內嵌 `<script>` 語法檢查；以實際 `data.json` 全部 71 則內容實測 Markdown 輸出（零 `undefined`／`[object Object]`、無重複 `vv`、CLI 版本與重置作者欄位正確），並通過 `file://` 連結省略、多行標題摺疊、`V` 前綴去重、`javascript:` 過濾、反引號標籤跳脫、CRLF 正規化、空欄位略過、連點計時器重置與圖示文字還原、剪貼簿失敗提示，以及 `m` 快捷鍵防護邊界測試；`git diff --stat` 為 `index.html` 新增 125 行（0 行刪除）。

---

## 2026-12-30 — 強化進階篩選面板：快速日期區間膠囊與標籤即時搜尋

- **優化內容**：
  1. **快速日期區間膠囊（`shiftIsoDate`、`getDatePresetAnchor`、`getDateRangePresets`、`renderDatePresets`）**：於進階篩選面板的「日期區間」新增「近 7 天」、「近 14 天」、「本月」、「上月」四組一鍵膠囊按鈕，以純 UTC 日期運算避免跨時區誤差（正確處理跨年與閏年 2 月），錨定於 `last_synced_at` 與最新文章日期較新者（無資料時回退 UTC+8 今日），並即時顯示當前來源分頁下的筆數（套用 `tabular-nums`）；支援再次點擊取消選取，與單日時間軸及手動日期欄位雙向同步（`aria-pressed` 狀態與共用連結檢視退出防護）。
  2. **標籤即時搜尋與已選標籤置頂保留（`#tagSearchInput`、`#tagFilterMeta`、`#tagSearchClearBtn`）**：針對目前已達 155 個的唯一標籤清單新增緊湊搜尋輸入框與標籤計數摘要，輸入後立即橫跨全部標籤進行不分大小寫篩選並以既有 `highlightPlainText` 安全標示命中片段（補充 `.chip.selected .search-mark` 確保選取狀態淺／深色主題對比清晰）；未搜尋且未展開時會將已選取的冷門標籤置頂保留並準確換算剩餘 `+N 更多` 數量，同時於桌機版展開狀態加上適度高度捲動上限（行動版維持單層底部抽屜捲動）。
  3. **鍵盤與重設互動整合**：於 `#tagSearchInput` 按 `Esc` 會先清空標籤搜尋（再按一次才關閉篩選面板），「重設全部」與頂層清除篩選皆同步清空標籤搜尋，並為狀態／標籤／日期膠囊補齊 `aria-pressed` 無障礙屬性。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：靜態 HTML ID 無重複（78 個唯一 ID）、`<style>` 大括號成對平衡（613／613）、`vm.Script` 與 `node --check` 通過內嵌 `<script>` 語法檢查；以今日實際 `data.json`（72 則內容、155 個唯一標籤）實測跨年／閏年日期換算、四組快速區間筆數（近 7 天 4 則、近 14 天 13 則、本月 53 則、上月 19 則）、來源分頁統計、單日覆寫狀態、冷門已選標籤（`Usage Limits`）置頂與 `+142 更多` 計數、展開／收合切換、`mcp` 關鍵字螢光標示、XSS（`<img src=x onerror=alert(1)>`）跳脫及正規表達式特殊字元 `(CLI` 邊界測試，全數通過。

---

## 2026-12-31 — 新增「全部」分頁近 30 天更新脈動堆疊圖與來源分佈總覽面板

- **優化內容**：
  1. **互動式近 30 天更新脈動堆疊柱狀圖（`computeOverviewStats`、`formatOverviewReadoutHtml`、`renderOverviewDashboard`）**：補齊「全部」預設首頁的專屬數據總覽卡片（與既有的「額度重置」、「Codex CLI」儀表板視覺一致，沿用 `--ov-chatgpt`／`--ov-codex`／`--ov-cli`／`--ov-resets` 雙主題色票與 `tabular-nums` 數字對齊），以 `getDatePresetAnchor()` 錨定近 30 天並呈現每日更新堆疊高度與無更新基線刻度；滑鼠懸停或鍵盤聚焦任一柱狀時，於圖表上方即時更新當日日期、總則數與各來源細目，點擊即可雙向篩選／取消篩選當日更新並保留焦點。
  2. **四大來源佔比條與快速切換圖例**：於柱狀圖下方新增橫向分段比例條與可點擊的來源圖例膠囊（顯示各來源累計則數與百分比），點擊即可直接切換至對應來源分頁、清除殘留的單日條件並平滑捲動來源列至可視位置；行動版自動縮緊為 30 欄等寬格線與 2×2 圖例排版避免橫向捲動。
  3. **可收合偏好記憶與顯示守衛（`initOverviewDashboard`、`OVERVIEW_COLLAPSED_STORAGE_KEY`）**：支援一鍵收合／展開（狀態記憶於 `localStorage`），桌機版收合時於標題列保留活躍天數與高峰摘要；僅在「全部」無搜尋、無收藏模式、無日期區間與無進階篩選時顯示，避免干擾搜尋結果與分享連結聚焦檢視。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：靜態 HTML ID 無重複（78 個唯一 ID）、`<style>` 大括號成對平衡（679／679）、`vm.Script` 與 `node --check` 通過內嵌 `<script>` 語法檢查；以今日實際 `data.json`（73 則內容、近 30 天 `2026-12-02`～`2026-12-31` 共 50 則、活躍 `20/30` 天、高峰 `12/11` 共 8 則、來源分佈 `33/14/15/11` 對應 `45%/19%/21%/15%`）實測 30 根柱狀與 4 顆來源膠囊標籤結構平衡、已選日期高亮、收合狀態切換、全部篩選條件隱藏守衛、近 30 天 0 則與同高峰日期排序邊界、XSS 跳脫及空日讀數，8 組測試全數通過。

---

## 2027-01-01 — 新增篩選視圖 URL 查詢參數同步與一鍵複製篩選連結

- **優化內容**：
  1. **雙向篩選 URL 狀態同步（`buildFilterShareUrl`、`syncFilterUrlState`、`scheduleFilterUrlSync`、`parseFilterParams`、`isValidIsoDate`）**：將可分享的篩選條件（來源 `source`、搜尋關鍵字 `q`、單日 `day`、日期區間 `from`／`to`、狀態 `status` 與標籤 `tag`）即時序列化至網址列查詢參數，支援重新整理保留檢視、加入書籤與瀏覽器上一頁／下一頁（`popstate`）還原。搜尋輸入採用 220ms debounce 避免頻繁呼叫 `replaceState`；多選 `status` 與 `tag` 改以重複參數序列化並排序去重，完整相容含中文與特殊符號的標籤，並保留無關查詢參數（如 `utm_*`）、限制 `q` 長度上限為 200 字元、驗證合法日曆日期（攔截 `2026-02-31` 等無效日期）及忽略非資料集內的無效來源／狀態／標籤；本機「我的收藏」因屬個人瀏覽器狀態故不納入分享連結，且於 `file://` 協定下安全略過受限的 History API。
  2. **一鍵複製篩選連結與指令面板整合（`#shareFilterBtn`、`copyFilterViewLink`）**：於 `.results-meta-right` 新增預設隱藏、僅在套用任一可分享篩選條件時顯示的「複製篩選連結」按鈕（沿用 `.share-card-btn` 樣式與勾選回饋動畫，行動版 `<= 680px` 僅顯示圖示保持版面精簡），並整合 `⌘K` 快速指令面板動作「複製目前篩選視圖連結」。
  3. **既有深層連結相容與衝突防護（`applyDeepLink`、`exitSharedFocusMode`、`toggleCardExpandedByElement`、`closeTranslationReader`）**：維持 `?item=<id>` 與 `#item=<id>` 單篇聚焦優先序（若 `item` 不存在則優雅回退至還原篩選條件）；於篩選檢視中展開／收合卡片或關閉全文閱讀器時，自動保留既有篩選網址而不被 `?item=` 覆蓋，且以篩選連結開啟頁面時略過自動展開首則卡片，讓使用者一眼掌握篩選結果。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：靜態 HTML ID 無重複（79 個唯一 ID）、`<style>` 大括號成對平衡（688／688）、`vm.Script` 與 `node --check` 通過內嵌 `<script>` 語法檢查；並以 Node `vm` 搭配今日實際 `data.json` 完成 11 項功能與邊界測試（初始篩選深層連結還原且不自動展開首卡、閏年與無效日期驗證、`buildFilterShareUrl` 參數排序／長度上限／`day` 優先／保留 `utm_*`、`parseFilterParams` 去重與無效值過濾及中文標籤往返、篩選中展開卡片不覆蓋網址、關閉閱讀器還原篩選網址、`?item=` 優先序與 `popstate` 回退、排除「我的收藏」、連點計時器重置與 `⌘K` 整合、debounce 合併與 `file://` 例外防護、`resetAllFilters` 清空網址），全數通過；`git diff --stat` 為 `index.html` 新增 299 行、刪除 24 行。

---

## 2027-01-02 — 新增展開卡片「相關更新」推薦與跨來源關聯跳轉

- **優化內容**：
  1. **IDF 加權餘弦相似度關聯引擎（`buildRelatedIndex`、`getRelatedItems`）**：依全部已收錄條目的標籤文件頻率計算 IDF 權重與餘弦相似度（最低門檻 `0.12`），自動壓低 `ChatGPT`、`Codex`、`Codex CLI`、`Pro`、`Plus` 等泛用標籤權重並抑制僅單一高頻標籤命中的雜訊；同分時依共同標籤數與發布日期由新到舊排序，並快取計算結果（於 `state.items` 參考、長度或首尾 ID 變動時自動失效重建）。
  2. **展開卡片「相關更新」區塊與關聯線索（`renderRelatedSection`）**：於展開卡片頁尾 `.card-footer-row` 上方新增響應式「相關更新」推薦列（桌機自適應多欄、行動版 `<= 680px` 單欄，無合格關聯時自動隱藏），顯示來源色點、日期、去重 `v` 前綴版本號、兩行截斷標題，以及最具區辨度的前 2 個共同標籤線索（全部動態欄位皆經 `escapeHtml` 跳脫），協助跨 ChatGPT 日誌、Codex 日誌、Codex CLI 與額度重置追蹤同一主題脈絡。
  3. **泛化卡片跳轉導覽與無障礙細節（`jumpToItemCard`、`jumpToCliCard`）**：將既有的 `jumpToCliCard` 抽離重構為共用跳轉函式 `jumpToItemCard`。點擊相關更新時，若僅被來源分頁隱藏會優先切換至「全部」而保留搜尋與進階篩選；若仍被其他條件或 `?item=` 單篇聚焦模式隱藏則自動退出聚焦／清除衝突篩選與 `tagSearch`、展開目標卡片並同步網址。跳轉時遵循 `prefers-reduced-motion`（切換 `auto`／`smooth`）、以 `{ preventScroll: true }` 同步焦點至目標 `.card-header`，並加上翡翠綠 `.related-jump-flash` 高亮提示（CLI 儀表板跳轉維持 `.cli-jump-flash`）。
- **修改檔案**：`index.html`、`OPTIMIZATION_LOG.md`
- **驗證結果**：靜態 HTML ID 無重複（79 個唯一 ID）、`<style>` 大括號成對平衡（720／720）、`vm.Script` 與 `node --check` 通過內嵌 `<script>` 語法檢查；以今日實際 `data.json`（74 則內容）實測全部 74 則關聯推薦（分佈：`0` 則 1 篇、`2` 則 2 篇、`3` 則 71 篇，其中 30 則含跨來源推薦，標籤結構零失衡、零 `undefined`／`[object Object]`），並通過快取重用與失效、XSS 跳脫、版本 `v` 前綴去重、單一泛用標籤雜訊抑制，以及 6 組 `jumpToItemCard`／`jumpToCliCard` 導覽路徑測試（原地展開與減少動態效果、僅切來源保留篩選、清除衝突篩選、退出單篇聚焦同步網址、CLI 專屬樣式保留、無效 ID 防護），全數通過；`git diff --stat` 為 `index.html` 新增 415 行、刪除 25 行。
