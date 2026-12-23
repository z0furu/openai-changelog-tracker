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
