#!/bin/bash
# macOS: double-click, or run bash launch-tuffy-reviews.command from Terminal.
set -eu
cd -- "$(dirname -- "$0")"

if [ ! -x .venv/bin/python ]; then
    echo "Python environment not found. Complete the one-time setup in README.md first."
    echo "Then run this launcher again."
    if [ -t 0 ]; then read -r -p "Press Enter to close. " reply; fi
    exit 1
fi

printf '%s\n' \
    'Starting TuffyReviews and preparing the saved Walmart product…' \
    'Keep this window open. Press Ctrl+C to stop.' \
    'Once startup completes, open your installed TuffyReviews extension.' \
    'First time: open chrome://extensions, enable Developer mode, and load the extension folder.' \
    'API: http://127.0.0.1:8000'
exec .venv/bin/python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
