# PLAN: first real daily briefing on the X3

Goal: a briefing with real summaries reaches the X3 e-ink screen, and repeats daily.

## Found during exploration (2026-12-09)

- The GitHub Action has run daily since October with **no API key**. Every run
  "succeeds" and commits a title-only `briefing.json` ("No summary today").
  45 commits on origin; local `main` is 44 behind (clean, fast-forwardable).
- `gh secret list` is empty. No Anthropic API key exists anywhere.
- Headless `claude -p --model sonnet --tools "" --json-schema ...` on this Mac
  returns `structured_output` `{summary, deep}` on the subscription in ~2 s. Proven.
- x3-link has the briefing flow on unmerged branch `feat/briefing` (3 commits
  ahead of main). Whether the build on the iPhone includes it is unknown.
- x3-eink-dashboard is on `fix/pet-nap`. Whether the flashed firmware has the
  Briefing screen is unknown (its PROGRESS ticks it as done).

## Options compared

| | launchd on the Mac + `claude -p` | GitHub Action + API key |
|---|---|---|
| Money | none (Claude Pro already paid) | pay-as-you-go, new key and billing |
| Secrets | none | one repo secret |
| Runs when | Mac awake (it is kept awake; launchd runs a missed job on wake) | always |
| Failure | Claude logout or 5h quota used up: keep yesterday's file | billing or key expiry |
| Work left | swap one function, one script, one plist | owner creates a key |

**Picked: launchd + `claude -p`.** Costs nothing and needs no credential.

## Locked decisions

1. The Mac generates; GitHub stays the host. The phone keeps fetching
   `raw.githubusercontent.com/FabriGu/x3-briefing/main/briefing.json`. No change to x3-link.
2. `claude_llm()` shells out to `claude -p` (stdlib `subprocess`), one call per topic,
   model alias `sonnet`, no tools, no MCP, no settings, no session files.
   The `anthropic` SDK path is deleted, not kept as a second backend.
3. If fewer than half the topics get a summary, exit non-zero and keep the previous
   `briefing.json`. A single failed topic still degrades to title-only as today.
4. The Action stops generating: no schedule, no commit step. It runs the unit tests on push only.
5. `run.sh` does: `git pull --ff-only`, generate, commit `briefing.json`, `git push`.
   launchd agent `work.guccione.x3-briefing` runs it at 06:30 local, logging to `~/Library/Logs/x3-briefing.log`.
6. Code work happens on branch `feat/launchd-claude`, merged to `main` after review.

## Steps

1. `git pull --ff-only` (catch up 44 bot commits). Branch `feat/launchd-claude`.
2. `briefing.py`: replace `claude_llm` with the `claude -p` subprocess version; add the
   all-failed guard; one test for each (fake subprocess output; all-failed keeps the file).
3. `run.sh` + `launchd/work.guccione.x3-briefing.plist` (PATH includes `/opt/homebrew/bin`).
4. `.github/workflows/daily.yml` -> `test.yml`: tests on push only.
5. README rewrite for the new setup; add `CLAUDE.md` (purpose, status, run + verify, gotchas).
6. Local real run to a scratch file; read two deep-dives for quality and length (<= 3500 chars, ASCII).
7. One `review-adversarial` pass via `~/.claude/skills/delegate`; fix valid findings.
8. Merge to `main`. **Ask before the first push.**
9. Push, then `./run.sh` once by hand: first real `briefing.json` on GitHub.
10. Install the launchd agent (`launchctl bootstrap gui/$UID ...`), `launchctl kickstart` once, check the log.
11. Owner: open the Briefing screen on the X3 with the phone nearby; confirm index and one deep-dive.
12. Tick the owner line in `x3-eink-dashboard/PROGRESS.md` (the only edit outside this repo).

## Non-goals

1. No new sources. 2026-reads + Hacker News only.
2. No redesign of the JSON shape, the device screen, or the BLE protocol.
3. No changes to x3-eink-dashboard or x3-link beyond what one end-to-end run needs
   (no merging their open branches, no reflashing unless step 11 proves it is required).

## Verify command

```sh
cd ~/Projects/x3-briefing && python3 -m unittest test_briefing && ./run.sh && sleep 300 && \
curl -s https://raw.githubusercontent.com/FabriGu/x3-briefing/main/briefing.json | python3 -c "
import json,sys,datetime
d=json.load(sys.stdin); t=d['topics']; ok=sum(bool(x['summary']) for x in t)
assert d['generated']==datetime.date.today().isoformat(), d['generated']
assert ok*2>=len(t)>0, f'{ok}/{len(t)} summarized'
print('ok', ok, 'of', len(t), 'summarized')"
```
(`sleep 300`: the raw CDN caches for about five minutes.) The device check in step 11 is by eye.

## Needs Fabrizio

- **Standing permission to push**: the daily job pushes one `briefing.json` commit to public `main` every morning, unattended.
- **Installing a launchd agent** on the Mac (persists across reboots).
- **Phone**: confirm the installed X3 Link build includes `feat/briefing`; if not, an Xcode build to the phone.
- **Device**: look at the X3 Briefing screen (step 11). Reflash only if the screen is missing.
- No money, no credentials, no data deleted.
