#!/usr/bin/env python3
"""Sync OpenAI / ChatGPT / Codex updates into data.json with Traditional Chinese summaries.

Sources (inspired by jack24254029/codex-changelog-tracker & ClaudeChangeLog):
1. OpenAI Merged Changelog RSS (`codex-changelog` & `codex-cli-changelog`):
   - Official RSS feed: https://learn.chatgpt.com/docs/changelog/rss.xml
   - Official web index: https://learn.chatgpt.com/docs/changelog
   - Splits into Codex CLI Releases (`codex-cli-changelog`) and Codex / ChatGPT product updates (`codex-changelog`)
2. ChatGPT Release Notes (`chatgpt-release-notes`):
   - Official Help Center page: https://help.openai.com/en/articles/6825453-chatgpt-release-notes
   - Cross-deduplicated & merged with official RSS using (date, slug) matching + ALIASES
3. Codex Resets (`codex-resets`):
   - Public API: https://codex-resets.com/api/v1/status & resets?limit=100
   - Tracks regular resets, banked resets, scheduled notices, and reset cadence stats

Summarization:
- Local Claude Code CLI (Claude Pro/Max subscription, $0 API cost) via JSON Schema
- Optional Anthropic Claude API via forced Tool Use

Notification:
- Telegram Bot API with source labels (only when >= 1 new item is added and not --dry-run)
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup

DEFAULT_RSS_URL = "https://learn.chatgpt.com/docs/changelog/rss.xml"
DEFAULT_CHANGELOG_WEB_URL = "https://learn.chatgpt.com/docs/changelog"
DEFAULT_HELP_URL = "https://help.openai.com/en/articles/6825453-chatgpt-release-notes"
DEFAULT_RESETS_API_BASE = "https://codex-resets.com/api/v1/"
DEFAULT_RESETS_WEB_URL = "https://codex-resets.com/zh-TW"

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-5-5"
DEFAULT_CLAUDE_CLI_MODEL = "sonnet"
DEFAULT_LOOKBACK_DAYS = 14
DEFAULT_CLI_LIMIT = 6
DEFAULT_RESETS_LIMIT = 5

TAIPEI_TZ = timezone(timedelta(hours=8))

SOURCE_CHATGPT_NOTES = "chatgpt-release-notes"
SOURCE_CODEX_CHANGELOG = "codex-changelog"
SOURCE_CODEX_CLI = "codex-cli-changelog"
SOURCE_CODEX_RESETS = "codex-resets"

SOURCE_NOTIFY_LABELS = {
    SOURCE_CHATGPT_NOTES: "ChatGPT 日誌",
    SOURCE_CODEX_CHANGELOG: "Codex 日誌",
    SOURCE_CODEX_CLI: "Codex CLI",
    SOURCE_CODEX_RESETS: "額度重置",
}

VALID_STATUSES = [
    "GA",
    "Beta",
    "整合上線",
    "模型更新",
    "退役",
    "改版",
    "額度重置",
    "政策更新",
]

# Known announcements that appear under slightly different titles across RSS and Help Center
ALIASES: dict[tuple[str, str], str] = {
    ("2026-12-14", "Skydive in ChatGPT for Mac"): "codex-2026-12-14-skydive",
    ("2026-11-17", "GPT-6.2 Astra and Sol in ChatGPT Work and Codex"): "codex-gpt-62-astra",
}

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; OpenAIChangelogTracker/1.0; "
        "+https://learn.chatgpt.com/docs/changelog)"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

SUMMARY_TOOL = {
    "name": "record_changelog_summary",
    "description": "Record a structured Traditional Chinese summary of an OpenAI / ChatGPT / Codex update.",
    "input_schema": {
        "type": "object",
        "properties": {
            "status": {
                "type": "string",
                "enum": VALID_STATUSES,
                "description": (
                    "發佈狀態枚舉值：GA（正式全面開放）、Beta（測試版／研究預覽）、"
                    "整合上線（新功能上線或產品整併）、模型更新（新模型發布、預設模型切換或能力升級）、"
                    "退役（模型或功能停用／下線）、改版（介面、CLI 版本或架構調整）、"
                    "額度重置（Codex 一般重置、預存重置或重置預告）、"
                    "政策更新（安全、合規、用量配額或使用政策調整）。"
                ),
            },
            "tags": {
                "type": "array",
                "items": {"type": "string"},
                "minItems": 2,
                "maxItems": 6,
                "description": (
                    "2 到 6 個精準標籤，優先保留官方原文專有名詞（如 ChatGPT、Codex、Codex CLI、"
                    "GPT-6.3 Astra、macOS、Windows、iOS、MCP、Skills、Plus、Pro、Business、Enterprise 等）。"
                ),
            },
            "summary": {
                "type": "string",
                "description": (
                    "核心功能與解決的問題：2~3 句精煉且具深度的繁體中文說明，保留專有名詞原文。"
                ),
            },
            "mechanism": {
                "type": "string",
                "description": (
                    "運作機制、技術細節與變更範圍：以繁體中文具體說明底層行為、主要更新重點、限制或影響範圍；"
                    "條列呈現更佳。"
                ),
            },
            "plans": {
                "type": "string",
                "description": (
                    "適用方案與對象：以繁體中文與官方方案名稱清楚標示（如 Free / Plus / Pro / Business / "
                    "Enterprise / Edu / API / Codex CLI 等）。若原文未明說，依據中繼資料合理推斷並註明。"
                ),
            },
            "setup": {
                "type": "string",
                "description": (
                    "啟用方式、設定路徑、升級指令或注意事項：以繁體中文說明如何開啟、更新方式、設定檔（如 config.toml / AGENTS.md）"
                    "或下線遷移步驟；若為自動生效則明確說明。"
                ),
            },
        },
        "required": ["status", "tags", "summary", "mechanism", "plans", "setup"],
    },
}

SYSTEM_PROMPT = """你是一位資深的 AI 產品與開發者平台技術編輯，負責將 OpenAI（ChatGPT、Codex、Codex CLI 與額度重置公告）的官方更新整理為高品質的「繁體中文深度摘要」。

撰寫規範：
1. 所有說明欄位一律使用台灣慣用的**繁體中文**（例如：介面、外掛、權限、專案、設定、快取、部署、預設、封存、終端機、程式碼庫）。禁止出現簡體字或中國大陸用語（如「设置」「默认」「用户」「软件」「优化」「日志」請改用「設定」「預設」「使用者」「軟體」「最佳化」「日誌」）。
2. 嚴格保留官方專有名詞、產品名稱、模型名稱、指令與方案名稱原文，不要強行翻譯，例如：OpenAI、ChatGPT、Codex、Codex CLI、Codex App、GPT-6.3 Astra、GPT-6.2、MCP、Skills、Hooks、Work、Skydive、Read Aloud、Voice、config.toml、AGENTS.md、GA、Beta、Free、Plus、Pro、Business、Enterprise、Edu、API、macOS、Windows、WSL、Linux、iOS、Android、GitHub、VS Code。
3. 忠於原文事實，不捏造未提及的數字、路徑或方案限制；若細節篇幅簡短（例如額度重置貼文或無詳細亮點的 CLI 小版本），請誠實指出原文僅涵蓋的範圍並補充實用的查閱方向。
4. 語氣專業、清晰、精實，方便工程師、產品經理與團隊管理者快速掌握影響範圍與行動項目。
5. 務必回傳符合 JSON Schema / 工具規格的結構化結果。"""


@dataclass
class UpdateDetail:
    id: str
    source: str
    date: str
    title: str
    url: str
    lead: str = ""
    body: str = ""
    meta: dict[str, list[str]] = field(default_factory=dict)
    required_tags: list[str] = field(default_factory=list)
    default_status: str = "整合上線"
    version: str = ""
    author: str = ""
    category: str = ""
    help_title: str = ""
    fallback_record: dict[str, Any] | None = None


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "entry"


def html_to_clean_text(raw_html: str) -> str:
    if not raw_html:
        return ""
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup.find_all(["script", "style", "noscript"]):
        tag.decompose()
    lines: list[str] = []
    for elem in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "pre"]):
        if elem.name == "li" and elem.find_parent("li"):
            continue
        text = " ".join(elem.get_text(" ", strip=True).split())
        if not text:
            continue
        if elem.name in ("h1", "h2", "h3", "h4"):
            lines.append(f"## {text}")
        elif elem.name == "li":
            lines.append(f"- {text}")
        else:
            lines.append(text)
    if not lines:
        plain = " ".join(soup.get_text(" ", strip=True).split())
        return plain
    return "\n".join(lines)


def parse_version_from_title(title: str) -> str:
    m = re.search(r"Codex CLI(?: Release)?:?\s+v?(\d+(?:\.\d+){1,3})\b", title)
    return m.group(1) if m else ""


def detect_cli_platforms_and_settings(raw_html: str) -> tuple[list[str], list[str]]:
    highlight = raw_html.split("<h2>Changelog</h2>")[0]
    plain = html.unescape(re.sub(r"<[^>]*>", " ", highlight))
    platform_patterns = {
        "Windows": r"\bWindows\b",
        "macOS": r"\bmacOS\b|\bMac\b",
        "WSL": r"\bWSL2?\b",
        "Linux": r"\b(?:Linux|Ubuntu|Fedora)\b",
    }
    platforms = [k for k, pat in platform_patterns.items() if re.search(pat, plain, re.I)]
    setting_patterns = {
        "config.toml": r"\bconfig\.toml\b",
        "AGENTS.md": r"\bAGENTS\.md\b",
        "experimental flags": r"\bfeatures\.\w+|/experimental\b|\bexperimental flags?\b",
    }
    settings = [k for k, pat in setting_patterns.items() if re.search(pat, highlight, re.I)]
    return platforms, settings


def is_empty_cli_release(raw_html: str) -> bool:
    stripped = raw_html.strip()
    return bool(
        re.match(
            r"^<h2>Changelog</h2>|^<h2>Chores</h2>\s*(?:<\w+>\s*)+(?:No verified|Release highlights could not)",
            stripped,
            re.I,
        )
    )


def fetch_openai_rss_details(
    session: requests.Session,
    rss_url: str,
) -> tuple[list[UpdateDetail], list[UpdateDetail]]:
    """Fetch OpenAI merged changelog RSS and split into (codex_product_items, codex_cli_items)."""
    resp = session.get(rss_url, headers=REQUEST_HEADERS, timeout=35)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    product_items: list[UpdateDetail] = []
    cli_items: list[UpdateDetail] = []
    seen_uids: set[str] = set()

    for node in root.findall("channel/item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        pub_raw = (node.findtext("pubDate") or "").strip()
        if not title or not link or not pub_raw:
            continue

        try:
            pub_date = parsedate_to_datetime(pub_raw).date().isoformat()
        except Exception:
            continue

        parsed_link = urlsplit(link)
        uid = parsed_link.fragment.strip() or f"{pub_date}-{slugify(title)}"
        if uid in seen_uids:
            continue
        seen_uids.add(uid)

        raw_html = node.findtext("{*}encoded") or node.findtext("description") or ""
        version = parse_version_from_title(title)

        if version or title.startswith("Codex CLI"):
            highlight_html = raw_html.split("<h2>Changelog</h2>")[0] or raw_html
            body_text = html_to_clean_text(highlight_html)[:9000]
            platforms, settings = detect_cli_platforms_and_settings(raw_html)
            meta: dict[str, list[str]] = {"Source": ["OpenAI Codex CLI Changelog (RSS)"]}
            if version:
                meta["Version"] = [f"v{version}"]
            if platforms:
                meta["Platforms"] = platforms
            if settings:
                meta["Settings"] = settings

            fallback: dict[str, Any] | None = None
            if version and is_empty_cli_release(raw_html):
                fallback = {
                    "status": "改版",
                    "tags": ["Codex CLI", f"v{version}", "Maintenance"],
                    "summary": (
                        f"Codex CLI 發布 v{version} 維護版本，官方於發行日誌未列出額外的功能亮點或詳細摘要，"
                        "建議前往 GitHub Release 查看此版本的完整程式碼差異（Changelog）。"
                    ),
                    "mechanism": "本次發行未附上結構化的 New Features 或 Bug Fixes 條目，通常屬於例行維護、建置修正或細部相依更新。",
                    "plans": "適用於所有安裝並使用 OpenAI Codex CLI 的開發者（含 ChatGPT Plus / Pro / Business / Enterprise 與 API 使用者）。",
                    "setup": "可透過原本的安裝方式（例如 `npm install -g @openai/codex@latest` 或 `brew upgrade codex`）更新至最新版本，並至官方連結檢視 GitHub 差異。",
                }

            cli_items.append(
                UpdateDetail(
                    id=uid,
                    source=SOURCE_CODEX_CLI,
                    date=pub_date,
                    title=title,
                    url=link,
                    lead=f"Codex CLI v{version} release notes" if version else title,
                    body=body_text,
                    meta=meta,
                    required_tags=["Codex CLI"] + ([f"v{version}"] if version else []),
                    default_status="改版",
                    version=version,
                    category="CLI",
                    fallback_record=fallback,
                )
            )
        else:
            body_text = html_to_clean_text(raw_html)[:9000]
            products = []
            if re.search(r"\bChatGPT\b|\bWork\b", title, re.I):
                products.append("ChatGPT")
            if re.search(r"\bCodex\b", f"{title} {body_text}", re.I) or not products:
                products.append("Codex")
            meta = {
                "Source": ["OpenAI Official Changelog (RSS)"],
                "Products": products,
            }
            default_status = "整合上線"
            if re.search(r"retir|deprecat|removed|discontinu", title, re.I):
                default_status = "退役"
            elif re.search(r"\bGPT[-‑]\d", title, re.I):
                default_status = "模型更新"

            product_items.append(
                UpdateDetail(
                    id=uid,
                    source=SOURCE_CODEX_CHANGELOG,
                    date=pub_date,
                    title=title,
                    url=link,
                    lead=(node.findtext("description") or "").strip(),
                    body=body_text,
                    meta=meta,
                    required_tags=products[:2],
                    default_status=default_status,
                )
            )

    return product_items, cli_items


class _HelpReleaseNotesParser(HTMLParser):
    """Parse OpenAI Help Center ChatGPT Release Notes into (tag, heading, body) sections."""

    def __init__(self) -> None:
        super().__init__()
        self.heading: str | None = None
        self.sections: list[tuple[str, list[str], list[str]]] = []
        self.ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript"):
            self.ignored += 1
        elif tag in ("h1", "h2"):
            self.heading = tag
            self.sections.append((tag, [], []))
        elif tag in ("p", "li", "br") and self.sections and not self.ignored and not self.heading:
            self.sections[-1][2].append("\n")

    def handle_data(self, data: str) -> None:
        if self.sections and not self.ignored:
            self.sections[-1][1 if self.heading else 2].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript"):
            self.ignored = max(0, self.ignored - 1)
        elif tag == self.heading:
            self.heading = None


def fetch_chatgpt_release_notes(
    session: requests.Session,
    help_url: str,
    rss_product_items: list[UpdateDetail],
    since_date: str | None = None,
) -> list[UpdateDetail]:
    """Fetch ChatGPT Release Notes from help.openai.com and merge cross-posted RSS entries."""
    resp = session.get(help_url, headers=REQUEST_HEADERS, timeout=35)
    resp.raise_for_status()

    parser = _HelpReleaseNotesParser()
    parser.feed(resp.text)

    rss_by_id = {item.id: item for item in rss_product_items}
    rss_by_date_slug = {(item.date, slugify(item.title)): item for item in rss_product_items}

    results: list[UpdateDetail] = []
    seen_ids: set[str] = set()
    current_date: str | None = None

    for tag, heading_parts, body_parts in parser.sections:
        heading = " ".join("".join(heading_parts).split())
        if tag == "h1":
            try:
                current_date = datetime.strptime(heading, "%B %d, %Y").date().isoformat()
            except ValueError:
                current_date = None
            if current_date and since_date and current_date < since_date:
                break
            continue

        if not current_date or not heading:
            continue

        raw_body = "".join(body_parts)
        cleaned_lines = [
            " ".join(line.split())
            for line in raw_body.splitlines()
            if line.strip()
        ]
        body_text = "\n".join(cleaned_lines)[:9000]

        # Check cross-source match with official RSS
        alias_uid = ALIASES.get((current_date, heading))
        matched_rss = (
            rss_by_id.get(alias_uid)
            if alias_uid
            else rss_by_date_slug.get((current_date, slugify(heading)))
        )

        if matched_rss is not None:
            matched_rss.help_title = heading
            matched_rss.meta.setdefault("Source", []).append("ChatGPT Release Notes (Help Center)")
            if "ChatGPT" not in matched_rss.required_tags:
                matched_rss.required_tags.insert(0, "ChatGPT")
            if body_text and body_text not in matched_rss.body:
                matched_rss.body = (
                    f"{matched_rss.body}\n\n[ChatGPT Release Notes 補充內容]\n{body_text}"
                )[:10000]
            continue

        entry_slug = slugify(heading)
        uid = f"chatgpt-{current_date}-{entry_slug}"
        if uid in seen_ids:
            continue
        seen_ids.add(uid)

        default_status = "整合上線"
        if re.search(r"retir|deprecat|removed|discontinu", heading, re.I):
            default_status = "退役"
        elif re.search(r"\bGPT[-‑]\d", heading, re.I):
            default_status = "模型更新"

        results.append(
            UpdateDetail(
                id=uid,
                source=SOURCE_CHATGPT_NOTES,
                date=current_date,
                title=heading,
                url=help_url,
                lead=heading,
                body=body_text or heading,
                meta={
                    "Source": ["ChatGPT Release Notes (OpenAI Help Center)"],
                    "Products": ["ChatGPT"],
                },
                required_tags=["ChatGPT"],
                default_status=default_status,
                help_title=heading,
            )
        )

    return results


def fetch_codex_resets(
    session: requests.Session,
    api_base: str,
    cache_path: Path,
    limit: int = DEFAULT_RESETS_LIMIT,
    since_date: str | None = None,
) -> tuple[list[UpdateDetail], dict[str, Any] | None]:
    """Fetch Codex Resets public API status & recent history with ETag caching and graceful fallback."""
    cached: dict[str, Any] = {}
    if cache_path.is_file():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cached = {}
    fresh_cache: dict[str, Any] = {}

    def api_get(path: str) -> dict[str, Any]:
        url = api_base.rstrip("/") + "/" + path.lstrip("/")
        headers = dict(REQUEST_HEADERS)
        prior = cached.get(path, {})
        if prior.get("etag") and prior.get("body"):
            headers["If-None-Match"] = prior["etag"]
        resp = session.get(url, headers=headers, timeout=15)
        if resp.status_code == 304 and prior.get("body"):
            fresh_cache[path] = prior
            return prior["body"]
        resp.raise_for_status()
        payload = resp.json()
        fresh_cache[path] = {"etag": resp.headers.get("ETag"), "body": payload}
        return payload

    try:
        status_payload = api_get("status")
        resets_payload = api_get("resets?limit=50")
    except Exception as exc:
        print(f"  [WARN] Codex Resets API fetch failed ({exc}); keeping previous reset stats.", file=sys.stderr)
        return [], None

    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(fresh_cache, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass

    status_data = status_payload.get("data", {})
    latest = status_data.get("latest_reset") or {}
    scheduled = status_data.get("scheduled_reset")
    stats_obj = status_data.get("stats") or {}

    reset_stats: dict[str, Any] = {
        "total": stats_obj.get("total"),
        "last_reset_at": stats_obj.get("last_reset_at") or latest.get("announced_at"),
        "last_reset_type": latest.get("reset_type"),
        "last_reset_text": latest.get("text", ""),
        "last_reset_url": (latest.get("source") or {}).get("url") or DEFAULT_RESETS_WEB_URL,
        "days_since_last": stats_obj.get("days_since_last"),
        "avg_interval_days": stats_obj.get("avg_interval_days"),
        "scheduled_reset": (
            {
                "id": scheduled.get("id"),
                "reset_type": scheduled.get("reset_type"),
                "announced_at": scheduled.get("announced_at"),
                "scheduled_for": scheduled.get("scheduled_for"),
                "text": scheduled.get("text", ""),
                "url": (scheduled.get("source") or {}).get("url") or DEFAULT_RESETS_WEB_URL,
            }
            if isinstance(scheduled, dict)
            else None
        ),
        "checked_at": datetime.now(TAIPEI_TZ).isoformat(timespec="seconds"),
    }

    rows = resets_payload.get("data") or []
    details: list[UpdateDetail] = []
    for row in rows:
        row_id = str(row.get("id") or "").strip()
        announced_at = str(row.get("announced_at") or "").strip()
        reset_type = str(row.get("reset_type") or "regular").strip()
        text = str(row.get("text") or "").strip()
        src_obj = row.get("source") or {}
        src_type = str(src_obj.get("type") or "observed")
        src_url = str(src_obj.get("url") or DEFAULT_RESETS_WEB_URL)
        author = str(src_obj.get("author") or "")

        if not row_id or not announced_at:
            continue
        try:
            dt_taipei = datetime.fromisoformat(announced_at.replace("Z", "+00:00")).astimezone(TAIPEI_TZ)
            row_date = dt_taipei.date().isoformat()
            time_str = dt_taipei.strftime("%Y-%m-%d %H:%M UTC+8")
        except ValueError:
            continue

        if since_date and row_date < since_date and len(details) >= limit:
            continue

        type_zh = "一般重置" if reset_type == "regular" else "預存重置（Banked Reset）"
        src_label = f"X 貼文（@{author}）" if src_type == "x_post" and author else "社群觀測紀錄"
        title = f"Codex {type_zh}｜{row_date}"

        body_parts = [
            f"重置類型：{type_zh} ({reset_type})",
            f"公告時間：{time_str}",
            f"資訊來源：{src_label}",
            f"原文內容：{text}",
            "背景說明：一般重置（regular）會自動套用至符合資格的帳號；預存重置（banked）通常需在期限內手動兌換或領取。",
        ]
        details.append(
            UpdateDetail(
                id=f"reset-{row_id}",
                source=SOURCE_CODEX_RESETS,
                date=row_date,
                title=title,
                url=src_url,
                lead=text,
                body="\n".join(body_parts),
                meta={
                    "Source": ["Codex Resets API (codex-resets.com)"],
                    "Reset Type": [type_zh],
                    "Origin": [src_label],
                },
                required_tags=["Codex", "額度重置", "一般重置" if reset_type == "regular" else "預存重置"],
                default_status="額度重置",
                author=f"@{author}" if author else "Codex Resets",
                category=reset_type,
            )
        )
        if len(details) >= limit:
            break

    return details, reset_stats


def load_dotenv_file(env_path: Path) -> None:
    """Load simple KEY=VALUE lines from .env without overriding existing environment variables."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if key and key not in os.environ:
            os.environ[key] = val


def find_claude_cli() -> str | None:
    """Locate the local Claude Code CLI executable."""
    explicit = os.getenv("CLAUDE_CLI_PATH", "").strip()
    if explicit and Path(explicit).is_file():
        return explicit
    which_path = shutil.which("claude")
    if which_path:
        return which_path
    fallback = Path.home() / ".local" / "bin" / "claude"
    if fallback.is_file():
        return str(fallback)
    return None


def build_summary_record(detail: UpdateDetail, result: dict[str, Any]) -> dict[str, Any]:
    status = str(result.get("status") or detail.default_status)
    if detail.source == SOURCE_CODEX_RESETS:
        status = "額度重置"
    if status not in VALID_STATUSES:
        status = detail.default_status if detail.default_status in VALID_STATUSES else "整合上線"

    raw_tags = [str(t).strip() for t in result.get("tags", []) if str(t).strip()]
    tags: list[str] = []
    seen_lower: set[str] = set()
    for t in list(detail.required_tags) + raw_tags:
        low = t.lower()
        if t and low not in seen_lower:
            seen_lower.add(low)
            tags.append(t)
    if not tags:
        tags = ["OpenAI"]

    record: dict[str, Any] = {
        "id": detail.id,
        "source": detail.source,
        "date": detail.date,
        "title": detail.title,
        "status": status,
        "tags": tags[:6],
        "summary": str(result.get("summary", "")).strip(),
        "mechanism": str(result.get("mechanism", "")).strip(),
        "plans": str(result.get("plans", "")).strip(),
        "setup": str(result.get("setup", "")).strip(),
        "url": detail.url,
    }
    if detail.version:
        record["version"] = detail.version
    if detail.author:
        record["author"] = detail.author
    if detail.category:
        record["category"] = detail.category
    if detail.help_title:
        record["help_title"] = detail.help_title
    return record


def build_user_prompt(detail: UpdateDetail) -> str:
    meta_lines = [f"- {k}: {', '.join(v)}" for k, v in detail.meta.items()]
    meta_block = "\n".join(meta_lines) if meta_lines else "（無額外中繼資料）"
    return (
        f"請閱讀以下 OpenAI / ChatGPT / Codex 更新原文，產出繁體中文深度摘要：\n\n"
        f"日期：{detail.date}\n"
        f"來源類型：{SOURCE_NOTIFY_LABELS.get(detail.source, detail.source)}\n"
        f"標題：{detail.title}\n"
        f"官方／來源網址：{detail.url}\n"
        f"摘要引言：{detail.lead or '（無）'}\n"
        f"中繼資料：\n{meta_block}\n\n"
        f"正文內容：\n{detail.body or detail.lead or detail.title}"
    )


def summarize_with_claude_cli(
    cli_path: str,
    model: str,
    detail: UpdateDetail,
) -> dict[str, Any]:
    """Use local Claude Code CLI (Claude Pro/Max subscription, $0 API cost) with JSON Schema output."""
    if detail.fallback_record is not None:
        return build_summary_record(detail, detail.fallback_record)

    full_prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        "請直接回傳符合 JSON Schema 的結構化繁體中文摘要。\n\n"
        f"{build_user_prompt(detail)}"
    )
    schema_json = json.dumps(SUMMARY_TOOL["input_schema"], ensure_ascii=False)
    cmd = [
        cli_path,
        "-p",
        "--output-format",
        "json",
        "--no-session-persistence",
        "--tools",
        "",
        "--model",
        model,
        "--json-schema",
        schema_json,
        full_prompt,
    ]
    # Use local Pro/Max subscription instead of API billing
    env = os.environ.copy()
    env.pop("ANTHROPIC_API_KEY", None)

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                env=env,
            )
            if proc.returncode != 0:
                raise RuntimeError(
                    f"claude CLI exited {proc.returncode}: {(proc.stderr or proc.stdout).strip()[:400]}"
                )
            envelope = json.loads(proc.stdout)
            if envelope.get("is_error"):
                raise RuntimeError(f"claude CLI returned error: {envelope.get('result')}")
            structured = envelope.get("structured_output")
            if isinstance(structured, dict):
                return build_summary_record(detail, structured)
            raw_result = envelope.get("result")
            if isinstance(raw_result, str) and raw_result.strip():
                parsed = json.loads(raw_result)
                if isinstance(parsed, dict):
                    return build_summary_record(detail, parsed)
            raise RuntimeError("claude CLI response did not contain structured_output JSON.")
        except Exception as exc:
            last_err = exc
            if attempt < 3:
                wait = 3 * attempt
                print(
                    f"  [WARN] Claude CLI attempt {attempt} failed ({exc}); retrying in {wait}s...",
                    file=sys.stderr,
                )
                time.sleep(wait)
    raise RuntimeError(f"Failed to summarize '{detail.title}' via claude CLI: {last_err}")


def summarize_with_anthropic_api(
    client: Any,
    model: str,
    detail: UpdateDetail,
) -> dict[str, Any]:
    """Call Anthropic Claude API with forced Tool Use to generate structured Traditional Chinese summary."""
    if detail.fallback_record is not None:
        return build_summary_record(detail, detail.fallback_record)

    user_prompt = build_user_prompt(detail)
    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            response = client.messages.create(
                model=model,
                max_tokens=1600,
                temperature=0.2,
                system=SYSTEM_PROMPT,
                tools=[SUMMARY_TOOL],
                tool_choice={"type": "tool", "name": "record_changelog_summary"},
                messages=[{"role": "user", "content": user_prompt}],
            )
            for block in response.content:
                if getattr(block, "type", None) == "tool_use" and block.name == "record_changelog_summary":
                    return build_summary_record(detail, dict(block.input))
            raise RuntimeError("Anthropic response did not contain a tool_use block.")
        except Exception as exc:
            last_err = exc
            if attempt < 3:
                wait = 2 * attempt
                print(
                    f"  [WARN] Anthropic API attempt {attempt} failed ({exc}); retrying in {wait}s...",
                    file=sys.stderr,
                )
                time.sleep(wait)
    raise RuntimeError(f"Failed to summarize '{detail.title}' after 3 attempts: {last_err}")


def load_data(data_path: Path) -> dict[str, Any]:
    if not data_path.exists():
        return {
            "last_synced_at": "",
            "rss_url": DEFAULT_RSS_URL,
            "help_url": DEFAULT_HELP_URL,
            "resets_url": DEFAULT_RESETS_WEB_URL,
            "tracked_since": "",
            "reset_stats": None,
            "items": [],
        }
    with data_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Invalid data.json format at {data_path}")
    data.setdefault("rss_url", DEFAULT_RSS_URL)
    data.setdefault("help_url", DEFAULT_HELP_URL)
    data.setdefault("resets_url", DEFAULT_RESETS_WEB_URL)
    data.setdefault("items", [])
    return data


def save_data(data_path: Path, data: dict[str, Any]) -> None:
    data_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = data_path.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp_path.replace(data_path)


def sort_items(items: list[dict[str, Any]], source_order: dict[str, int]) -> list[dict[str, Any]]:
    """Sort items by date descending; within the same date preserve official publish order."""
    indexed = list(enumerate(items))

    def sort_key(pair: tuple[int, dict[str, Any]]) -> tuple[int, int, int]:
        orig_idx, item = pair
        d = item.get("date", "1970-01-01")
        try:
            date_ord = date.fromisoformat(d).toordinal()
        except ValueError:
            date_ord = 0
        order = source_order.get(str(item.get("id", "")), 10_000 + orig_idx)
        return (-date_ord, order, orig_idx)

    indexed.sort(key=sort_key)
    return [item for _, item in indexed]


def send_telegram_notification(new_items: list[dict[str, Any]]) -> None:
    """Send Telegram Bot notification summarizing newly added OpenAI changelog items."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    site_url = os.getenv("SITE_URL", "").strip()

    if not bot_token or not chat_id:
        print("Telegram notification skipped (TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set).")
        return

    header = f"🔔 <b>OpenAI Changelog 新增 {len(new_items)} 則更新</b>\n"
    footer = ""
    if site_url:
        escaped_site = html.escape(site_url, quote=True)
        footer = f'\n\n👉 <a href="{escaped_site}">開啟 OpenAI Changelog 繁體中文追蹤站</a>'

    lines: list[str] = []
    for item in new_items:
        d = html.escape(item.get("date", ""))
        title = html.escape(item.get("title", ""))
        status = html.escape(item.get("status", ""))
        url = html.escape(item.get("url", ""), quote=True)
        src_key = item.get("source") or SOURCE_CODEX_CHANGELOG
        src_label = html.escape(SOURCE_NOTIFY_LABELS.get(src_key, "OpenAI 日誌"))
        lines.append(
            f'• <code>[{d}]</code> <b>[{src_label}]</b> [{status}] <a href="{url}">{title}</a>'
        )

    max_len = 3900
    messages: list[str] = []
    current = header
    for line in lines:
        addition = "\n" + line
        if len(current) + len(addition) + len(footer) > max_len:
            messages.append(current)
            current = line
        else:
            current += addition
    current += footer
    messages.append(current)

    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    for msg in messages:
        resp = requests.post(
            api_url,
            json={
                "chat_id": chat_id,
                "text": msg,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=20,
        )
        resp.raise_for_status()

    print(f"Telegram notification sent ({len(messages)} message(s)).")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sync official OpenAI / ChatGPT / Codex updates & resets into data.json."
    )
    parser.add_argument(
        "--data",
        default="data.json",
        help="Path to data.json (default: data.json).",
    )
    parser.add_argument(
        "--rss-url",
        default=DEFAULT_RSS_URL,
        help=f"OpenAI merged changelog RSS URL (default: {DEFAULT_RSS_URL}).",
    )
    parser.add_argument(
        "--help-url",
        default=DEFAULT_HELP_URL,
        help=f"ChatGPT Release Notes URL (default: {DEFAULT_HELP_URL}).",
    )
    parser.add_argument(
        "--resets-api",
        default=DEFAULT_RESETS_API_BASE,
        help=f"Codex Resets API base URL (default: {DEFAULT_RESETS_API_BASE}).",
    )
    parser.add_argument(
        "--since",
        default="",
        help="Minimum publish date YYYY-MM-DD to sync (default: tracked_since or last 14 days).",
    )
    parser.add_argument(
        "--cli-limit",
        type=int,
        default=DEFAULT_CLI_LIMIT,
        help=f"Maximum Codex CLI releases to consider (default: {DEFAULT_CLI_LIMIT}).",
    )
    parser.add_argument(
        "--resets-limit",
        type=int,
        default=DEFAULT_RESETS_LIMIT,
        help=f"Maximum Codex Resets records to consider (default: {DEFAULT_RESETS_LIMIT}).",
    )
    parser.add_argument(
        "--backend",
        choices=["auto", "claude-cli", "anthropic-api"],
        default="auto",
        help="Summarization backend (default: auto, prefers local claude-cli).",
    )
    parser.add_argument(
        "--model",
        default="",
        help="Model override (e.g., sonnet / opus for claude-cli, or full model ID for anthropic-api).",
    )
    parser.add_argument(
        "--skip-chatgpt",
        action="store_true",
        help="Skip ChatGPT Release Notes (help.openai.com).",
    )
    parser.add_argument(
        "--skip-cli",
        action="store_true",
        help="Skip Codex CLI releases.",
    )
    parser.add_argument(
        "--skip-resets",
        action="store_true",
        help="Skip Codex Resets API.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and preview new entries without calling LLM, modifying data.json, or sending Telegram.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    repo_root = Path(__file__).resolve().parents[1]
    load_dotenv_file(repo_root / ".env")
    args = parse_args(argv)

    data_path = Path(args.data)
    if not data_path.is_absolute():
        data_path = repo_root / data_path

    data = load_data(data_path)
    existing_items: list[dict[str, Any]] = data.get("items", [])
    existing_ids = {str(item.get("id", "")) for item in existing_items}

    since_date = args.since.strip() or data.get("tracked_since") or (
        (datetime.now(TAIPEI_TZ).date() - timedelta(days=DEFAULT_LOOKBACK_DAYS)).isoformat()
    )
    print(f"Sync window: since >= {since_date} (existing items: {len(existing_items)})")

    session = requests.Session()
    candidates: list[UpdateDetail] = []
    source_order: dict[str, int] = {}

    # 1. Fetch OpenAI merged RSS (Codex product & Codex CLI)
    print(f"[1/3] Fetching OpenAI merged RSS: {args.rss_url}")
    rss_products, rss_cli = fetch_openai_rss_details(session, args.rss_url)
    print(f"      Found {len(rss_products)} product updates and {len(rss_cli)} Codex CLI releases in RSS.")

    # 2. Fetch ChatGPT Release Notes and cross-merge with RSS
    chatgpt_notes: list[UpdateDetail] = []
    if not args.skip_chatgpt:
        print(f"[2/3] Fetching ChatGPT Release Notes: {args.help_url}")
        try:
            chatgpt_notes = fetch_chatgpt_release_notes(
                session,
                args.help_url,
                rss_products,
                since_date=since_date,
            )
            print(f"      Found {len(chatgpt_notes)} unique ChatGPT Release Notes entries (after RSS dedup).")
        except Exception as exc:
            print(f"  [WARN] ChatGPT Release Notes fetch failed ({exc}); continuing with other sources.", file=sys.stderr)
    else:
        print("[2/3] Skipping ChatGPT Release Notes (--skip-chatgpt).")

    # Filter RSS products & CLI by since_date / cli_limit
    filtered_products = [item for item in rss_products if item.date >= since_date]
    filtered_cli = (
        []
        if args.skip_cli
        else [item for item in rss_cli[: args.cli_limit] if item.date >= since_date]
    )
    # If cli_limit was set and no CLI releases fell in since_date, still keep top 1 latest CLI on fresh init
    if not args.skip_cli and not filtered_cli and not existing_items and rss_cli:
        filtered_cli = rss_cli[: min(3, args.cli_limit)]

    # 3. Fetch Codex Resets API
    resets_details: list[UpdateDetail] = []
    reset_stats: dict[str, Any] | None = None
    if not args.skip_resets:
        print(f"[3/3] Fetching Codex Resets API: {args.resets_api}")
        resets_details, reset_stats = fetch_codex_resets(
            session,
            args.resets_api,
            cache_path=repo_root / "state" / "codex_resets_cache.json",
            limit=args.resets_limit,
            since_date=since_date,
        )
        print(f"      Found {len(resets_details)} recent reset records.")
    else:
        print("[3/3] Skipping Codex Resets API (--skip-resets).")

    all_fetched = chatgpt_notes + filtered_products + filtered_cli + resets_details
    for idx, item in enumerate(all_fetched):
        source_order[item.id] = idx

    new_details = [item for item in all_fetched if item.id not in existing_ids]
    print(f"\nNew unsynced items detected: {len(new_details)}")
    for d in new_details:
        label = SOURCE_NOTIFY_LABELS.get(d.source, d.source)
        print(f"  + [{d.date}] [{label}] {d.title} ({d.id})")

    if args.dry_run:
        print("\nDry run complete. No LLM calls, no data.json write, no notifications.")
        if reset_stats:
            print(
                f"Reset stats preview: total={reset_stats.get('total')}, "
                f"last={reset_stats.get('last_reset_at')}, "
                f"days_since={reset_stats.get('days_since_last')}, "
                f"avg_interval={reset_stats.get('avg_interval_days')}d"
            )
        return 0

    now_iso = datetime.now(TAIPEI_TZ).isoformat(timespec="seconds")

    # Resolve backend only if we actually need LLM summarization
    needs_llm = any(d.fallback_record is None for d in new_details)
    backend = args.backend
    cli_path: str | None = None
    api_client: Any = None
    model = args.model.strip()

    if needs_llm:
        if backend == "auto":
            cli_path = find_claude_cli()
            if cli_path:
                backend = "claude-cli"
            elif os.getenv("ANTHROPIC_API_KEY", "").strip():
                backend = "anthropic-api"
            else:
                raise RuntimeError(
                    "Neither local `claude` CLI nor `ANTHROPIC_API_KEY` found. "
                    "Install/login Claude Code CLI or set ANTHROPIC_API_KEY."
                )
        elif backend == "claude-cli":
            cli_path = find_claude_cli()
            if not cli_path:
                raise RuntimeError("`claude` CLI not found on PATH or ~/.local/bin/claude.")
        elif backend == "anthropic-api":
            if not os.getenv("ANTHROPIC_API_KEY", "").strip():
                raise RuntimeError("ANTHROPIC_API_KEY is required for --backend anthropic-api.")

        if backend == "claude-cli":
            model = model or os.getenv("CLAUDE_CLI_MODEL", DEFAULT_CLAUDE_CLI_MODEL).strip()
            print(f"\nSummarizing {len(new_details)} item(s) via claude-cli (model={model}, $0 API cost)...")
        else:
            import anthropic  # type: ignore

            model = model or os.getenv("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL).strip()
            api_client = anthropic.Anthropic()
            print(f"\nSummarizing {len(new_details)} item(s) via anthropic-api (model={model})...")

    newly_added: list[dict[str, Any]] = []
    merged_items = list(existing_items)

    for idx, detail in enumerate(new_details, 1):
        label = SOURCE_NOTIFY_LABELS.get(detail.source, detail.source)
        print(f"  ({idx}/{len(new_details)}) [{label}] {detail.date} — {detail.title}")
        if detail.fallback_record is not None:
            record = build_summary_record(detail, detail.fallback_record)
        elif backend == "claude-cli":
            record = summarize_with_claude_cli(cli_path or "claude", model, detail)
        else:
            record = summarize_with_anthropic_api(api_client, model, detail)

        newly_added.append(record)
        merged_items.append(record)

        # Save incrementally so interrupted runs preserve progress
        data["last_synced_at"] = now_iso
        data["rss_url"] = args.rss_url
        data["help_url"] = args.help_url
        data["resets_url"] = DEFAULT_RESETS_WEB_URL
        if not data.get("tracked_since") or since_date < data["tracked_since"]:
            data["tracked_since"] = since_date
        if reset_stats is not None:
            data["reset_stats"] = reset_stats
        data["items"] = sort_items(merged_items, source_order)
        save_data(data_path, data)

    # Even if 0 new items, refresh last_synced_at & reset_stats
    if not newly_added:
        data["last_synced_at"] = now_iso
        data["rss_url"] = args.rss_url
        data["help_url"] = args.help_url
        data["resets_url"] = DEFAULT_RESETS_WEB_URL
        if not data.get("tracked_since"):
            data["tracked_since"] = since_date
        if reset_stats is not None:
            data["reset_stats"] = reset_stats
        data["items"] = sort_items(merged_items, source_order)
        save_data(data_path, data)

    print(f"\nSaved {len(data['items'])} total items ({len(newly_added)} new) to {data_path}.")

    if newly_added:
        try:
            send_telegram_notification(newly_added)
        except Exception as exc:
            print(f"[WARN] Telegram notification failed: {exc}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
