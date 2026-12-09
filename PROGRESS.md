# PROGRESS

See PLAN.md. Gate: nothing below step 0 starts until the orchestrator releases the plan.

- [x] 0. Explore read-only, write PLAN.md + PROGRESS.md, report question (2026-12-09)
- [x] 1. `git pull --ff-only`, branch `feat/launchd-claude`
- [x] 2. `briefing.py`: `claude -p` backend, all-failed guard, two tests
- [x] 3. `run.sh` + launchd plist
- [x] 4. Workflow: tests on push only
- [x] 5. README + CLAUDE.md
- [x] 6. Local real run to a scratch file, read two deep-dives (8/8 summarized, 71 s, 2026-12-09)
- [x] 7. review-adversarial pass (codex), 9 findings, all addressed; third real run 8/8 (2026-12-09)
- [ ] 8. Merge to main, ask before first push
- [ ] 9. Push + `./run.sh` by hand: first real briefing.json on GitHub
- [ ] 10. Install launchd agent, kickstart once, check log
- [ ] 11. Owner: Briefing screen on the X3 shows index + one deep-dive
- [ ] 12. Tick owner line in x3-eink-dashboard/PROGRESS.md
