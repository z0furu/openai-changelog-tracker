#!/usr/bin/env bash
set -euo pipefail

# Ensure launchd has access to Homebrew, local AI CLIs, and system git
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

mkdir -p "$REPO_DIR/logs"

echo "========================================"
echo "[$(date '+%Y-%m-%d %H:%M:%S %z')] Starting local OpenAI Changelog sync"

# Sync latest remote commits before running (if origin remote is configured)
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && git remote get-url origin >/dev/null 2>&1; then
  git pull --rebase --autostash origin main
fi

# Run changelog sync using local Claude Pro/Max subscription CLI ($0 API cost)
"$REPO_DIR/.venv/bin/python" "$REPO_DIR/scripts/sync_changelog.py" --backend claude-cli "$@"

# Commit and push data.json, state/, guides/, and assets/ if modified (triggers GitHub Pages auto-deploy)
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && [[ -n "$(git status --porcelain data.json state guides assets/diagrams assets/media 2>/dev/null || true)" ]]; then
  git add data.json
  for path in state guides assets/diagrams assets/media; do
    if [[ -e "$path" ]]; then
      git add "$path"
    fi
  done
  git commit -m "chore(data): sync OpenAI changelog ($(TZ=Asia/Taipei date +%Y-%m-%d))"
  if git remote get-url origin >/dev/null 2>&1; then
    git push origin main
    echo "[$(date '+%Y-%m-%d %H:%M:%S %z')] Pushed updated data/state/guides to origin/main."
  else
    echo "[$(date '+%Y-%m-%d %H:%M:%S %z')] Committed locally (no origin remote configured yet)."
  fi
else
  echo "[$(date '+%Y-%m-%d %H:%M:%S %z')] No data.json or state changes to push."
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S %z')] Finished."
