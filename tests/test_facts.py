"""Run plugins/httparchive/skills/httparchive/template/facts.py on fixture Markdown.

python3 -m unittest discover tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "plugins", "httparchive", "skills", "httparchive",
                      "template", "facts.py")

FACTS = {
    "chrome.worse.functional": 28,
    "chrome.worse.lost_content": 2,
    "chrome.pages": 1085,
    "worse.min": 11,
    "worse.max": 16,
    "worse.share": 0.0000525,
    "counter.share.min": 2.3,
    "kb": 11234,
}


class Facts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        sys.path.insert(0, os.path.dirname(SCRIPT))
        import facts
        self.facts = facts
        cwd = os.getcwd()
        os.chdir(self.dir)
        try:
            for k, v in FACTS.items():
                facts.record(k, v, f"definition of {k}")
        finally:
            os.chdir(cwd)

    def tearDown(self):
        sys.path.remove(os.path.dirname(SCRIPT))
        self.tmp.cleanup()

    def check(self, text):
        with open(os.path.join(self.dir, "a.md"), "w") as f:
            f.write(text)
        p = subprocess.run([sys.executable, SCRIPT, "check", "a.md"], cwd=self.dir, capture_output=True, text=True)
        return p.returncode, p.stdout

    def test_matching(self):
        code, out = self.check(
            "28<!--chrome.worse.functional--> functional and 2<!--chrome.worse.lost_content--> lost content "
            "on 1,085<!--chrome.pages--> pages: 11<!--worse.min-->–16<!--worse.max--> per crawl, "
            "~0.00005%<!--worse.share--> of pages, 2<!--counter.share.min-->% of counter pages, "
            "about 11,000<!--kb--> bodies. Firefox 143<!--lit-->.\n")
        self.assertEqual(code, 0, out)

    def test_wrong_number_for_label(self):
        code, out = self.check("30<!--chrome.worse.functional--> functional\n")
        self.assertEqual(code, 1)
        self.assertIn("doesn't match chrome.worse.functional = 28", out)

    def test_rounding_needs_approximation(self):
        self.assertEqual(self.check("30<!--chrome.worse.functional-->\n")[0], 1)
        self.assertEqual(self.check("~30<!--chrome.worse.functional-->\n")[0], 0)
        self.assertEqual(self.check("11,000<!--kb-->\n")[0], 1)

    def test_unmarked_and_unknown(self):
        code, out = self.check("723 pages, 5<!--nope--> sites\n")
        self.assertEqual(code, 1)
        self.assertIn("'723' has no marker", out)
        self.assertIn("cites nope, which data/facts.json lacks", out)

    def test_skipped(self):
        code, out = self.check(
            "# Title\n\n## 1. Section\n\n1. Step `counter 4872` and A/A2, f355f4a, CC-MAIN-2026-39.\n"
            "On 2026-11-01 with 0.42.0, see #10687 and whatwg/html#2212, "
            "[link](https://example.com/a/123?x=4) https://example.org/9 <a href=\"x/5\">y</a> "
            "<!-- 7 notes -->\n\n| A | B |\n|---|:--:|\n\n```\n99 lines\n```\n")
        self.assertEqual(code, 0, out)

    def test_strip(self):
        with open(os.path.join(self.dir, "c.md"), "w") as f:
            f.write("28<!--chrome.worse.functional--> pages <!-- a note -->\n")
        p = subprocess.run([sys.executable, SCRIPT, "strip", "c.md"], cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(p.stdout, "28 pages <!-- a note -->\n")

    def test_record_rejects_non_numbers(self):
        cwd = os.getcwd()
        os.chdir(self.dir)
        try:
            with self.assertRaises(TypeError):
                self.facts.record("x", "28", "a string")
        finally:
            os.chdir(cwd)
        with open(os.path.join(self.dir, "data", "facts.json")) as f:
            self.assertEqual(json.load(f)["chrome.pages"]["value"], 1085)


if __name__ == "__main__":
    unittest.main()
