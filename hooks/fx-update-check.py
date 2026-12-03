#!/usr/bin/env python3
# PreToolUse hook: block commands that launch Firefox through WebDriver
# (`./wpt run ... firefox`, geckodriver, or a Python script using Selenium or
# starting geckodriver)
# while a Firefox update is staged. A fresh profile would otherwise spawn
# org.mozilla.updater, which needs authorization and hangs on a password prompt.
import glob
import json
import os
import re
import shlex
import sys

# Firefox stages updates per install: <UPDATES>/<bundle path without .app>/updates/0.
UPDATES = os.path.expanduser("~/Library/Caches/Mozilla/updates")

hook_input = json.load(sys.stdin)
command = hook_input.get("tool_input", {}).get("command", "")
cwd = hook_input.get("cwd") or os.getcwd()


SEPARATORS = set(";&|()\n")
WRAPPERS = {"env", "exec", "nohup", "time", "caffeinate"}
KEYWORDS = {"do", "then", "else", "elif", "if", "while", "until", "!", "{", "}"}
PYTHON = re.compile(r"python[\d.]*$")
HEREDOC = re.compile(r"(?<!<)<<(-?)\s*(['\"]?)([\w.-]+)\2")


def split_heredocs(text):
    """Return the command without heredoc bodies, the bodies fed to Python, and the bodies
    written to files (`cat > x.py <<EOF`), by path."""
    lines = text.split("\n")
    kept, python_bodies, files = [], [], {}
    i = 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        i += 1
        for m in HEREDOC.finditer(line):
            body = []
            while i < len(lines) and (lines[i].strip() if m.group(1) else lines[i]) != m.group(3):
                body.append(lines[i])
                i += 1
            i += 1
            body = "\n".join(body)
            before = line[: m.start()]
            target = re.search(r">\s*(\S+)\s*$", before)
            if target:
                files[target.group(1)] = body
            elif any(PYTHON.match(os.path.basename(w)) for w in before.split()):
                python_bodies.append(body)
    return "\n".join(kept), python_bodies, files


command, heredoc_sources, heredoc_files = split_heredocs(command)


def simple_commands():
    """Split the command into simple commands' word lists, dropping redirections."""
    lex = shlex.shlex(command, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace = " \t"
    lex.whitespace_split = True
    try:
        tokens = list(lex)
    except ValueError:
        tokens = command.split()
    words = []
    skip = False
    for token in tokens:
        if set(token) <= SEPARATORS:
            if words:
                yield words
            words = []
        elif set(token) <= set("<>&"):
            skip = True
        elif skip:
            skip = False
        else:
            words.append(token)
    if words:
        yield words


def command_words(words):
    """Drop leading shell keywords, variable assignments and wrappers (`env`, `uv run`, ...)."""
    i = 0
    while i < len(words):
        w = words[i]
        if (
            w in KEYWORDS
            or re.match(r"\w+=", w)
            or w in WRAPPERS
            or (w == "run" and i and words[i - 1] == "uv")
        ):
            i += 1
        elif w == "uv" and i + 1 < len(words) and words[i + 1] == "run":
            i += 1
        elif w.startswith("-") and i and words[i - 1] in WRAPPERS:
            i += 1
        else:
            break
    return words[i:]


def scripts_run():
    """Yield (inline code, None) or (None, script path) for each Python program the command
    runs: `python [opts] script.py`, `python -c CODE`, `python - <<EOF` or `./script.py`,
    possibly after `env`, `uv run` and the like. Arguments naming .py files (`git add x.py`)
    don't count."""
    for source in heredoc_sources:
        yield source, None
    for words in simple_commands():
        words = command_words(words)
        if not words:
            continue
        if words[0].endswith(".py"):
            yield None, words[0]
        elif PYTHON.match(os.path.basename(words[0])):
            j = 1
            while j < len(words):
                w = words[j]
                if w == "-c" and j + 1 < len(words):
                    yield words[j + 1], None
                    break
                if w in ("-m", "-"):
                    break
                j += 2 if w in ("-W", "-X") else 1
                if not w.startswith("-"):
                    yield None, w
                    break


def python_sources():
    """Yield the Python code the command runs, with the modules it imports from its own
    directory."""
    written = {
        os.path.realpath(os.path.join(cwd, os.path.expanduser(p))): body
        for p, body in heredoc_files.items()
    }
    pending = [
        (source, cwd) if path is None else (None, os.path.join(cwd, os.path.expanduser(path)))
        for source, path in scripts_run()
    ]
    seen = set()
    while pending:
        source, path = pending.pop()
        if source is None:
            path = os.path.realpath(path)
            if path in seen:
                continue
            seen.add(path)
            if path in written:
                source = written[path]
            else:
                try:
                    with open(path, encoding="utf-8", errors="replace") as f:
                        source = f.read()
                except OSError:
                    continue
            path = os.path.dirname(path)
        yield source
        for names in re.findall(r"^[ \t]*(?:from[ \t]+(\w+)|import[ \t]+([\w \t,]+))", source, re.M):
            for name in re.split(r"[ \t,]+", " ".join(names)):
                if name:
                    pending.append((None, os.path.join(path, name + ".py")))


def launches_firefox():
    # Only command names count, so `pgrep -fl "geckodriver"` or `git add firefox.py` don't.
    for words in simple_commands():
        if any(w.startswith("GECKODRIVER=") for w in words):
            return True
        words = command_words(words)
        if not words:
            continue
        name = os.path.basename(words[0])
        if name == "geckodriver":
            return True
        if name == "wpt" and words[1:2] == ["run"]:
            for w in words[2:]:
                if re.fullmatch(r"(?:--product=)?firefox(?:_\w+)?", w):
                    return True
                # A product from a variable (`for b in chrome firefox; do ./wpt run $b`).
                if "$" in w and re.search(r"\bfirefox\b", command):
                    return True
    # A script that starts geckodriver itself names it in a string or reads $GECKODRIVER.
    return any(
        (re.search(r"\bselenium\b", source) and re.search(r"firefox", source, re.I))
        or re.search(r"[\"'](?:[^\"'\n]*/)?geckodriver[\"']|\bGECKODRIVER\b", source)
        for source in python_sources()
    )


if not launches_firefox():
    sys.exit(0)

def bundles_in_command():
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    for token in tokens:
        # "$FIREFOX" names whatever the environment sets it to.
        m = re.match(r"(?:[\w-]+=)?((?:~|/)[^\n]*?)\.app(?:/|$)", os.path.expandvars(token))
        if m:
            yield os.path.expanduser(m.group(1))


def bundles_in_sources():
    for source in python_sources():
        for m in re.finditer(r"[\"']((?:~|/)[^\"'\n]*?)\.app(?:/[^\"'\n]*)?[\"']", source):
            yield os.path.expanduser(m.group(1))


# A bundle named in the command (e.g. a local build passed as an argument) wins over defaults in
# the scripts it runs.
bundles = set(bundles_in_command()) or set(bundles_in_sources())
if bundles:
    statuses = [f"{UPDATES}/{b.lstrip('/')}/updates/0/update.status" for b in sorted(bundles)]
else:
    # Selenium and wpt pick an installed Firefox themselves; check them all.
    statuses = sorted(glob.glob(f"{UPDATES}/Applications/*/updates/0/update.status"))

for status in statuses:
    try:
        with open(status) as f:
            state = f.read().strip()
    except OSError:
        continue
    # pending* and applied* wait for the next start and applying is mid-update; succeeded and
    # failed are leftovers.
    if state.startswith(("pending", "applied", "applying")):
        app_name = status[len(UPDATES) + 1 :].split("/updates/0/")[0].split("/")[-1]
        print(
            f"{app_name} has a staged update ({status} says {state}). Ask the user to "
            f"restart {app_name}, and don't launch it via WebDriver until that changes.",
            file=sys.stderr,
        )
        sys.exit(2)
