# x3-briefing

Generates the daily `briefing.json` the X3 e-ink reader shows. **Status: active.**
One product in three repos: this (generator), `../x3-link` (iPhone BLE bridge,
`BriefingProvider`), `../x3-eink-dashboard` (firmware Briefing screen).

## Run + verify (from this folder, stdlib Python 3, no package manager)
```sh
python3 -m unittest test_briefing             # verify: must pass before any commit
python3 briefing.py --out /tmp/b.json         # real run via `claude -p`, publishes nothing
./run.sh                                      # the daily job: pull, generate, commit, PUSH
```
Full end-to-end verify command: see PLAN.md. Plan/progress: PLAN.md, PROGRESS.md.

## Hard constraints
- `briefing.json` shape (`generated`, `topics[{title, source, url, summary, deep}]`) is read by
  x3-link. Do not change it without changing `BriefingProvider.swift`.
- Device limits: ASCII 0x20-0x7E only, max 8 topics, summary <= 200 chars,
  title + deep < 4096 bytes on the wire. `MAX_*` constants in `briefing.py` encode these.
- The LLM is the `claude` CLI at `/opt/homebrew/bin/claude` on the Claude subscription. No API key, no SDK.
- `main` is public and is what the phone reads. `run.sh` refuses to run on any other branch.

## Gotchas
- AVOID "the run succeeded, so it worked": from Oct to Dec 2026 a GitHub Action with no API key
  went green daily while committing title-only briefings. Check that summaries are non-empty.
  The guard in `main()` (under half summarized = keep yesterday's file) exists for this.
- AVOID running Claude with tools here: article text is untrusted input. Keep `--tools ""`.
- `http_get` refuses non-public addresses, on redirects too (`check_public`): this runs on a home
  Mac, and a link to localhost or the LAN would otherwise be summarized and published.
- `run.sh` publishes only when the checkout equals `origin/main`, and commits `briefing.json` alone.
- `claude_llm` strips `ANTHROPIC_API_KEY` from the child env so a stray key never bills the API.
- raw.githubusercontent.com caches about 5 minutes; x3-link caches 1 hour.
- On failure `run.sh` posts one `stuck` line to Slack through `../ai-hq/hq`, once a day at most
  (stamp: `.git/stuck-alert`). To test the alert again the same day, delete the stamp.
- launchd log: `~/Library/Logs/x3-briefing.log`. Agent label: `work.guccione.x3-briefing`.

## Do not
- Do not add sources or dependencies without asking.
- Do not push by hand to `main` while the 06:30 job could be running.
