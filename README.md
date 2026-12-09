# x3-briefing

Daily AI morning briefing for my Xteink X3 e-ink reader. **Status: active.**

Every morning the Mac (launchd, 06:30) runs `run.sh`, which:
1. takes the newest links from [kickingkeys/2026-reads](https://github.com/kickingkeys/2026-reads) plus the top Hacker News stories
2. asks Claude for a short summary and a ~400-word deep-dive of each, through the
   headless `claude -p` CLI on the logged-in subscription (no API key)
3. commits and pushes `briefing.json` (ASCII only, since the device fonts are 7-bit)

The [x3-link](https://github.com/FabriGu/x3-link) iPhone app fetches
`https://raw.githubusercontent.com/FabriGu/x3-briefing/main/briefing.json`
and streams one section at a time to the device over BLE.

## Setup (once)
```sh
cp launchd/work.guccione.x3-briefing.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$UID ~/Library/LaunchAgents/work.guccione.x3-briefing.plist
launchctl kickstart gui/$UID/work.guccione.x3-briefing   # run now
tail ~/Library/Logs/x3-briefing.log
```
Remove: `launchctl bootout gui/$UID/work.guccione.x3-briefing`.

## Develop
```sh
python3 -m unittest test_briefing -v          # stdlib only, no Claude call
python3 briefing.py --dry-run --out /tmp/b.json   # live sources, placeholder text
python3 briefing.py --out /tmp/b.json             # real summaries, nothing published
```
A failed link or Claude call leaves a title-only topic. If fewer than half
the topics get a summary (logged out, quota used up), the run exits non-zero
and yesterday's `briefing.json` stays.
