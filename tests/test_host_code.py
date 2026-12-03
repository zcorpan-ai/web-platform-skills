"""Run skills/wpt/scripts/host_code.py on a fake wpt branch.

python3 -m unittest discover tests
"""
import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "wpt", "scripts", "host_code.py")

LISTED = {
    "tools/serve/serve.py": "tools",
    "dom/resources/handler.py": "script",
    "dom/run.sh": "script",
    "dom/__dir__.ini": "script",
    "tools/requirements.txt": "tools",
    "dom/requirements_extra.txt": "requirements",
    "wpt": "top-level",
    "dom/link.html": "symlink",
    "dom/exec.html": "executable",
    "dom/evil‮.py": "script",
}
UNLISTED = ["dom/test.html", "dom/test.any.js", "dom/test.html.headers"]


class HostCode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=self.repo, check=True, capture_output=True, text=True,
        ).stdout

    def write(self, path, text="x"):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)

    def run_script(self, *args):
        return subprocess.run(
            ["python3", SCRIPT, *args], cwd=self.repo, capture_output=True, text=True
        )

    def make_repo(self):
        self.git("init", "-q", "-b", "master")
        for path in ["wpt", "dom/exec.html", "dom/gone.py", "dom/test.html"]:
            self.write(path)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.git("remote", "add", "upstream", "https://github.com/web-platform-tests/wpt.git")
        self.git("update-ref", "refs/remotes/upstream/master", "HEAD")
        self.git("switch", "-q", "-c", "pr")

    def test_lists_host_code(self):
        self.make_repo()
        for path in LISTED:
            if path != "dom/link.html":
                self.write(path, "changed")
        for path in UNLISTED:
            self.write(path, "changed")
        os.symlink(os.path.expanduser("~/.ssh/id_rsa"), os.path.join(self.repo, "dom/link.html"))
        os.chmod(os.path.join(self.repo, "dom/exec.html"), 0o755)
        os.remove(os.path.join(self.repo, "dom/gone.py"))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "pr")
        out = self.run_script()
        self.assertEqual(out.returncode, 0, out.stderr)
        lines = out.stdout.splitlines()
        self.assertTrue(lines[0].startswith("head "))
        self.assertIn("base upstream/master", lines[0])
        got = {}
        for line in lines[1:]:
            why, path = line.split("\t")
            got[path.strip('"')] = why.split(" -> ")[0]
        self.assertIn('symlink -> "%s"' % os.path.expanduser("~/.ssh/id_rsa"), out.stdout)
        expected = {p.replace("‮", ""): why for p, why in LISTED.items()}
        self.assertEqual(got, expected)

    def test_none(self):
        self.make_repo()
        self.write("dom/test.html", "changed")
        self.git("commit", "-q", "-am", "pr")
        out = self.run_script()
        self.assertEqual(out.stdout.splitlines()[1:], ["none"])

    def test_no_wpt_remote(self):
        self.make_repo()
        self.git("remote", "remove", "upstream")
        out = self.run_script()
        self.assertNotEqual(out.returncode, 0)
        self.assertIn("pass a base", out.stderr)
        self.assertEqual(self.run_script("master").returncode, 0)


if __name__ == "__main__":
    unittest.main()
