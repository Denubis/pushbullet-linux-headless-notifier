#!/bin/bash
# Session startup: sync dependencies and set up environment

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
cd "$PROJECT_DIR" || exit 0

# Sync dependencies
if command -v uv &> /dev/null && [ -f pyproject.toml ]; then
    uv sync 2>/dev/null || true
fi

# Report current date
echo "Current date: $(date '+%Y-%m-%d %A')"

exit 0
