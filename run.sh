#!/bin/sh
# Daily job (launchd, see launchd/): regenerate briefing.json and publish it.
# Any failure exits non-zero and leaves yesterday's briefing on GitHub.
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
echo "== $(date)"
# A leftover feature branch must not receive (or publish) the daily commit.
[ "$(git branch --show-current)" = main ] || { echo "not on main - skipping"; exit 1; }
git pull -q --ff-only
python3 briefing.py
git add briefing.json
git diff --cached --quiet || git commit -q -m "briefing: $(date +%F)"
git push -q
