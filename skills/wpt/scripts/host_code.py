#!/usr/bin/env python3
"""List files a wpt branch changes that run on this machine rather than in the browser.

Usage (in a wpt checkout): host_code.py [<base>]

<base> defaults to master on the remote pointing at web-platform-tests/wpt; fetch it first.
Compares HEAD with its merge-base with <base>. Lists added or modified symlinks with their
targets (wptserve serves them), newly executable files, `tools/`, `*.py` (`./wpt` and wptserve
handlers run them), `*.sh`, `*.pth`, `*.ini`, `requirements*.txt`, and top-level files. Prints
"none" if there are none. Read-only.
"""
import json
import re
import subprocess
import sys
import unicodedata

LIMIT = 50


def git(*args):
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True, errors="replace"
    ).stdout


def default_base():
    for line in git("remote", "-v").splitlines():
        name, url = line.split()[:2]
        if re.search(r"web-platform-tests/wpt(?:\.git)?$", url):
            return f"{name}/master"
    sys.exit("No remote points at web-platform-tests/wpt; pass a base, e.g. origin/master.")


def clean(path):
    # Strip control, bidi and zero-width characters; JSON-quote the rest.
    return json.dumps(
        "".join(c for c in path if unicodedata.category(c) not in ("Cc", "Cf")),
        ensure_ascii=False,
    )


def reason(old_mode, new_mode, path):
    name = path.rsplit("/", 1)[-1]
    if new_mode == "120000":
        return "symlink"
    if path.startswith("tools/"):
        return "tools"
    if re.search(r"\.(py|sh|pth|ini)$", name):
        return "script"
    if re.match(r"requirements.*\.txt$", name):
        return "requirements"
    if "/" not in path:
        return "top-level"
    if new_mode == "100755" and old_mode != "100755":
        return "executable"
    return None


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else default_base()
    try:
        merge_base = git("merge-base", base, "HEAD").strip()
    except subprocess.CalledProcessError as e:
        sys.exit(f"git merge-base {base} HEAD failed: {e.stderr.strip()}")
    head = git("rev-parse", "HEAD").strip()
    print(f"head {head} base {base} merge-base {merge_base}")
    fields = git("diff", "--raw", "-z", "--no-renames", merge_base, head).split("\0")
    hits = []
    for meta, path in zip(fields[0::2], fields[1::2]):
        old_mode, new_mode, _, blob, status = meta.lstrip(":").split()
        if status == "D":
            continue
        why = reason(old_mode, new_mode, path)
        if why == "symlink":
            why += f" -> {clean(git('cat-file', 'blob', blob))}"
        if why:
            hits.append(f"{why}\t{clean(path)}")
    for line in hits[:LIMIT]:
        print(line)
    if len(hits) > LIMIT:
        print(f"... and {len(hits) - LIMIT} more")
    if not hits:
        print("none")


main()
