# OpenAI Changelog Tracker（OpenAI / Codex / ChatGPT 繁體中文更新追蹤站）

自動化靜態網站與同步管線：每日定時抓取 OpenAI 官方合併日誌 RSS（Codex & ChatGPT）、ChatGPT Release Notes 與 Codex 額度重置公開 API，透過本機 Claude Code CLI（`$0` API 費用）產出結構化繁體中文深度摘要並寫入 `data.json`，自動部署至 **GitHub Pages**；若有新更新，主動透過 **Telegram Bot** 發送通知。

- **線上網站**：https://z0furu.github.io/openai-changelog-tracker/

---

## 追蹤來源（參考 `jack24254029/codex-changelog-tracker`）

| 來源分頁 | 資料來源 | 內容說明 |
| :--- | :--- | :--- |
| **ChatGPT 日誌** (`chatgpt-release-notes`) | [ChatGPT Release Notes](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | ChatGPT 網頁版、桌面版、行動版與新模型/功能更新紀錄，自動與官方 RSS 交叉去重合併 |
| **Codex 日誌** (`codex-changelog`) | [OpenAI 合併日誌 RSS](https://learn.chatgpt.com/docs/changelog/rss.xml) | Codex App、Codex 產品功能、GPT 模型上線與退役、ChatGPT & Codex 共同公告 |
| **Codex CLI** (`codex-cli-changelog`) | [OpenAI 合併日誌 RSS](https://learn.chatgpt.com/docs/changelog/rss.xml) | Codex CLI 各版本發行重點（自動剝除原始 commit 雜訊、偵測影響平台與設定檔變更） |
| **額度重置** (`codex-resets`) | [Codex Resets API](https://codex-resets.com/api/docs) | Codex 一般重置、預存重置與重置預告紀錄，並彙整最近重置天數與平均重置間隔 |

---

## 運作模式（\$0 API 費用：本機 Claude Pro 訂閱 + GitHub Pages）

本專案支援兩種摘要後端（預設自動偵測）：

1. **`claude-cli`（推薦、\$0 API 費用）**：使用本機已登入 Claude Pro / Max 訂閱的 Claude Code CLI（`claude -p --output-format json --json-schema`）產出結構化繁體中文摘要。
   - 執行 `./scripts/run_local_sync.sh` 更新 `data.json` 並推送至 `origin/main`。
   - GitHub Actions 偵測到 `main` 的 `data.json` 變更後，自動建置並重新部署 GitHub Pages。
2. **`anthropic-api`（選配、純雲端）**：若未來想改由 GitHub Actions 雲端執行，可在 GitHub Secrets 設定 `ANTHROPIC_API_KEY` 並取消 `.github/workflows/daily-sync.yml` 中的 `schedule` 註解。

---

## 目錄結構

```text
OpenAIChangeLog/
├── index.html                  # 單頁前端介面（純 HTML/CSS/JS，免打包）
├── data.json                   # 結構化更新紀錄、重置統計與同步中繼資料
├── assets/
│   └── hero-cover.svg          # 頁面封面視覺（OpenAI 翡翠綠編排風格）
├── state/                      # 來源追蹤狀態（ETag / 已知項目指紋等）
├── guides/                     # 預留完整繁中長文翻譯頁目錄
├── .env.example                # 本機環境變數範本（複製為 .env 使用）
├── scripts/
│   ├── sync_changelog.py       # 抓多來源 → 去重合併 → LLM 摘要 → 更新 data.json → Telegram 通知
│   └── run_local_sync.sh       # 本機排程用腳本：pull → 同步 → commit & push 觸發部署
├── requirements.txt            # Python 套件相依清單
├── README.md                   # 設定與操作說明
└── .github/
    └── workflows/
        └── daily-sync.yml      # 推送自動部署 GitHub Pages（亦可選配雲端 API 同步）
```

---

## 本機設定與手動執行

### 1. 設定 `.env`（Telegram 通知與模型偏好）

複製 `.env.example` 為 `.env`（已被 `.gitignore` 排除，不會提交到 Git）：

```env
SITE_URL=https://z0furu.github.io/openai-changelog-tracker/
CLAUDE_CLI_MODEL=sonnet   # 可改為 opus（使用 Claude Pro 訂閱額度）
TELEGRAM_BOT_TOKEN=123456789:AA...
TELEGRAM_CHAT_ID=-1001234567890
```

### 2. 手動執行指令

```bash
# 乾跑預覽（不呼叫 LLM、不寫入 data.json、不發通知）
.venv/bin/python scripts/sync_changelog.py --dry-run

# 使用本機 Claude Pro 訂閱同步並推送觸發部署
./scripts/run_local_sync.sh

# 指定日期回補（例如從 2026-12-01 開始）
.venv/bin/python scripts/sync_changelog.py --backend claude-cli --since 2026-12-01

# 僅同步特定來源或限制單次筆數
.venv/bin/python scripts/sync_changelog.py --backend claude-cli --cli-limit 5 --resets-limit 5
```

### 3. macOS `launchd` 排程管理

排程檔位於 `~/Library/LaunchAgents/com.z0furu.openai-changelog-sync.plist`（每日 **08:50** 執行，與 Claude 追蹤站的 08:45 錯開 5 分鐘；若電腦休眠錯過，喚醒後會自動補跑，日誌寫入 `logs/sync.log`）：

```bash
# 立即手動觸發一次排程任務
launchctl kickstart -k gui/$(id -u)/com.z0furu.openai-changelog-sync

# 查看排程狀態與執行日誌
launchctl list | grep openai-changelog-sync
tail -n 50 logs/sync.log

# 暫停／移除排程
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/com.z0furu.openai-changelog-sync.plist
```

### 4. 本機預覽網站

```bash
python3 -m http.server 8788
# 瀏覽器開啟 http://localhost:8788
```
