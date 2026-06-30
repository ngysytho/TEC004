#!/bin/zsh

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
PROJECT_ROOT=$(cd "$SCRIPT_DIR/.." && pwd)

"$PROJECT_ROOT/.venv/bin/python" "$SCRIPT_DIR/dynamic_scraper.py" --keep-open --demo-delay 2
