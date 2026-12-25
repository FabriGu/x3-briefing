"""Checks run.sh's git logic in throwaway repos (no network, no Claude). Run: python3 -m unittest test_run"""

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest

RUN_SH = pathlib.Path(__file__).resolve().parent / "run.sh"
# pre-push hooks: "landed" delivers the commit, then makes the outer push report failure.
LANDED = "#!/bin/sh\ngit push -q --no-verify origin HEAD:refs/heads/main\nexit 1\n"
REJECTED = "#!/bin/sh\nexit 1\n"


class RunSh(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.repo = self.root / "repo"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.root / "origin"], check=True)
        subprocess.run(["git", "clone", "-q", self.root / "origin", self.repo],
                       check=True, capture_output=True)
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")
        self.git("checkout", "-q", "-B", "main")
        shutil.copy(RUN_SH, self.repo)
        (self.repo / "test_briefing.py").write_text(  # one test: Python 3.12+ exits 5 on none
            "import unittest\nclass T(unittest.TestCase):\n    def test(self): pass\n")
        (self.repo / "briefing.py").write_text(
            "import uuid\nopen('briefing.json', 'w').write(uuid.uuid4().hex)\n")
        (self.repo / ".gitignore").write_text("__pycache__/\n")
        (self.repo / "briefing.json").write_text("old")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "init")
        self.git("push", "-q", "-u", "origin", "main")
        self.hq = self.root / "hq"
        self.fake_hq(0)

    def fake_hq(self, code):
        self.hq.write_text(f'#!/bin/sh\necho "$@" >> "{self.root}/alerts"\nexit {code}\n')
        self.hq.chmod(0o755)

    def alerts(self):
        path = self.root / "alerts"
        return path.read_text().splitlines() if path.exists() else []

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def hook(self, body):
        path = self.repo / ".git/hooks/pre-push"
        path.write_text(body)
        path.chmod(0o755)

    def run_sh(self):
        return subprocess.run(["./run.sh"], cwd=self.repo, capture_output=True, text=True,
                              env={**os.environ, "HQ": str(self.hq)})

    def assert_published(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-parse", "HEAD"),
                         self.git("ls-remote", "origin", "refs/heads/main").split()[0])

    def test_push_that_landed_but_reported_failure_is_success(self):
        self.hook(LANDED)
        self.assert_published(self.run_sh())

    def test_rejected_push_is_undone_and_next_run_recovers(self):
        before = self.git("rev-parse", "HEAD")
        self.hook(REJECTED)
        self.assertEqual(self.run_sh().returncode, 1)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        (self.repo / ".git/hooks/pre-push").unlink()
        self.assert_published(self.run_sh())

    def test_leftover_file_does_not_block_pull(self):
        # The 2026-12-17 state: origin is one commit ahead, its file is left over here.
        (self.repo / "briefing.json").write_text("landed")
        self.git("commit", "-q", "-am", "landed")
        self.git("push", "-q")
        self.git("reset", "-q", "HEAD~1")
        self.assert_published(self.run_sh())

        self.assertEqual(self.alerts(), [])  # success never alerts

    def test_failure_alerts_once_a_day(self):
        self.hook(REJECTED)
        for _ in range(2):
            self.assertEqual(self.run_sh().returncode, 1)
        self.assertEqual(len(self.alerts()), 1)
        self.assertRegex(self.alerts()[0], r"^stuck x3-briefing .*exit 1.* --as Briefing$")
        (self.repo / ".git/stuck-alert").write_text("2000-01-01\n")  # a new day
        self.run_sh()
        self.assertEqual(len(self.alerts()), 2)

    def test_slack_failure_keeps_the_exit_code_and_next_run_publishes(self):
        (self.repo / "briefing.py").write_text("import sys\nsys.exit(3)\n")
        self.git("commit", "-q", "-am", "break")
        self.git("push", "-q")
        self.fake_hq(1)
        self.assertEqual(self.run_sh().returncode, 3)
        self.hq.unlink()
        (self.repo / ".git/stuck-alert").unlink()
        self.assertEqual(self.run_sh().returncode, 3)
        (self.repo / "briefing.py").write_text("open('briefing.json', 'w').write('fixed')\n")
        self.git("commit", "-q", "-am", "fix")
        self.git("push", "-q")
        self.assert_published(self.run_sh())


if __name__ == "__main__":
    unittest.main()
