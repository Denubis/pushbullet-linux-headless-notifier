#!/bin/bash
# Format and lint Python files using ruff (via uv)

FILE_PATH="${HOOK_FILE}"

# Only process Python files
if [[ ! "$FILE_PATH" =~ \.py$ ]]; then
    exit 0
fi

# Skip virtual environment files
if [[ "$FILE_PATH" =~ \.venv/ ]]; then
    exit 0
fi

PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}"
cd "$PROJECT_DIR" || exit 0

# Run ruff formatter if available
if uv run ruff --version &> /dev/null; then
    uv run ruff format "$FILE_PATH" 2>/dev/null || true
    uv run ruff check --fix "$FILE_PATH" 2>/dev/null || true
fi

exit 0
