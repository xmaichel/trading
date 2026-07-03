#!/bin/bash
# sync.sh — Pull → Add → Commit → Push
# Mismo script para todos los proyectos en ~/projects/

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR" || exit 1

echo "📥 Pulling latest..."
git pull --rebase 2>/dev/null || echo "  (no upstream yet)"

echo "📦 Staging changes..."
git add -A

# Commit con fecha si hay cambios
if ! git diff --cached --quiet; then
    COMMIT_MSG="sync $(date '+%Y-%m-%d %H:%M %Z')"
    git commit -m "$COMMIT_MSG"
    echo "✅ Committed: $COMMIT_MSG"
else
    echo "ℹ️  No changes to commit"
fi

echo "📤 Pushing..."
git push 2>/dev/null && echo "✅ Pushed" || echo "  (no remote configured)"
