"""Run hooks/fx-update-check.py on sample commands with a staged Firefox Nightly update.

python3 -m unittest discover tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(__file__), "..", "hooks", "fx-update-check.py")

BLOCK = [
    "./wpt run --no-pause --yes firefox dom/",
    "cd wpt && ./wpt run --product=firefox dom/",
    "for b in chrome firefox; do ./wpt run --channel=nightly $b t.html; done",
    "geckodriver --port 4444 &",
    "GECKODRIVER=/opt/homebrew/bin/geckodriver python3 run.py",
    "python3 - <<'EOF'\nfrom selenium import webdriver\nwebdriver.Firefox()\nEOF",
    "cat > r.py <<'EOF'\nfrom selenium import webdriver\nd = webdriver.Firefox()\nEOF\npython3 r.py",
]

ALLOW = [
    'pgrep -fl "safaridriver|geckodriver|chromedriver"',
    "ps aux | grep -E 'geckodriver|wpt serve' | grep -v grep",
    "./wpt run --webkit-port=safari --channel preview safari t.html; pgrep -fl firefox",
    "git add firefox_test.py && git commit -m 'Test firefox'",
    "cat > t.html <<'EOF'\n./wpt run firefox t.html\ngeckodriver\nEOF",
    "python3 - <<'EOF'\nimport re\nprint(re.sub('a', 'b', 'firefox'))\nEOF",
    # A local build has no staged update.
    "./wpt run --binary ~/src/obj/dist/Nightly.app/Contents/MacOS/firefox firefox t.html",
]


class FxUpdateCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        status = os.path.join(
            cls.home.name,
            "Library/Caches/Mozilla/updates/Applications/Firefox Nightly/updates/0/update.status",
        )
        os.makedirs(os.path.dirname(status))
        with open(status, "w") as f:
            f.write("pending\n")
        cls.cwd = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.home.cleanup()
        cls.cwd.cleanup()

    def run_hook(self, command):
        return subprocess.run(
            [sys.executable, "-I", HOOK],
            input=json.dumps({"tool_input": {"command": command}, "cwd": self.cwd.name}),
            capture_output=True,
            text=True,
            env={**os.environ, "HOME": self.home.name},
        ).returncode

    def test_block(self):
        for command in BLOCK:
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 2)

    def test_allow(self):
        for command in ALLOW:
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 0)


if __name__ == "__main__":
    unittest.main()
