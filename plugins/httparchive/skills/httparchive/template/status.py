# Updates status.html (gitignored), stamping the time so the user can tell a stuck run from a busy one.
# Usage: status.py EMOJI STATUS NOW FINDINGS
#   EMOJI: ⏳ while running, ✋ waiting on the user, ✅ done. STATUS: "About 1 h left (batch 3/8)",
#   "Waiting on you" or "Done". NOW: the current step or what you're waiting for. FINDINGS: a
#   paragraph on the findings so far, in plain text (it's HTML-escaped here).
import datetime, html, os, re, sys

emoji, status, now, findings = sys.argv[1:5]
repo = os.path.basename(os.getcwd())
p = 'status.html'
s = open(p, encoding='utf-8').read().replace('REPO', repo)
e = html.escape
s = re.sub(r'<title>.*?</title>', f'<title>{e(status)} · {e(repo)}</title>', s)
s = re.sub(r"(font-size='90'>).*?(</text>)", lambda m: m[1] + emoji + m[2], s)
s = re.sub(r'<p><b>\S+ .*?</b>\n<p><a', lambda m: f'<p><b>{emoji} {e(status)}</b>\n<p><a', s, flags=re.S)
s = re.sub(r'<p><b>Now:</b>.*\n', lambda m: f'<p><b>Now:</b> {e(now)}\n', s)
stamp = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
s = re.sub(r'<time id=updated datetime="[^"]*">.*?</time>', f'<time id=updated datetime="{stamp}">{stamp}</time>', s)
s = re.sub(r'<p><b>Findings so far:</b>.*?\n<script>', lambda m: f'<p><b>Findings so far:</b> {e(findings)}\n<script>', s, flags=re.S)
open(p, 'w', encoding='utf-8').write(s)
