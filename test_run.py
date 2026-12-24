"""Checks run.sh's git logic in throwaway repos (no network, no Claude). Run: python3 -m unittest test_run"""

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

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True,
                              capture_output=True, text=True).stdout.strip()

    def hook(self, body):
        path = self.repo / ".git/hooks/pre-push"
        path.write_text(body)
        path.chmod(0o755)

    def run_sh(self):
        return subprocess.run(["./run.sh"], cwd=self.repo, capture_output=True, text=True)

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


if __name__ == "__main__":
    unittest.main()
