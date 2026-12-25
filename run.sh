#!/bin/sh
# Daily job (launchd, see launchd/): regenerate briefing.json and publish it.
# Any failure exits non-zero and leaves yesterday's briefing on GitHub.
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
HQ="${HQ:-/Users/fabrizioguccione/Projects/ai-hq/hq}"
# On failure, say so in Slack, at most once a day (the day is stamped first, so a
# failed or slow post is not retried). The exit code stays the job's own, whatever Slack does.
alert() {
  code=$?
  set +e
  [ "$code" -eq 0 ] && exit 0
  today=$(date +%F)
  if [ "$(cat .git/stuck-alert 2>/dev/null)" != "$today" ] && echo "$today" > .git/stuck-alert; then
    "$HQ" stuck x3-briefing "Today's briefing failed (exit $code), the last one stays up. Log: ~/Library/Logs/x3-briefing.log" --as Briefing ||
      echo "Slack alert failed too"
  fi
  exit "$code"
}
trap alert EXIT
echo "== $(date)"
# main is public. Publish only when this checkout IS origin/main: a leftover
# feature branch or unpushed local commits must never ride along with the push.
[ "$(git branch --show-current)" = main ] || { echo "not on main - skipping"; exit 1; }
# briefing.json is generated: a leftover from a failed run must not block the pull.
git checkout -q HEAD -- briefing.json
git pull -q --ff-only
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] || { echo "main differs from origin/main - skipping"; exit 1; }
python3 -m unittest -q test_briefing
python3 briefing.py
git diff --quiet -- briefing.json && { echo "briefing.json unchanged"; exit 0; }
# Pathspec: commits briefing.json only, whatever else happens to be staged.
git commit -q -m "briefing: $(date +%F)" -- briefing.json
# A push can report failure after landing (connection reset, 2026-12-17): ask GitHub.
# A rejected push must not leave a local commit that blocks tomorrow's check.
git push -q origin HEAD:refs/heads/main ||
  { git fetch -q origin main && git merge-base --is-ancestor HEAD origin/main && echo "push reported failure but landed"; } ||
  { git reset -q HEAD~1; echo "push failed - commit undone"; exit 1; }
