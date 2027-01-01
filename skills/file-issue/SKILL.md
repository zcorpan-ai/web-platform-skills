---
name: file-issue
description: Use when drafting or filing a spec issue (WHATWG, W3C, or other GitHub-hosted specs) or a browser implementation bug (Chromium, WebKit, Mozilla Bugzilla), including pre-filling the new-issue form, or writing a WHATWG spec PR's description and checklist, or filing several issues or PRs that link to each other (e.g. a spec PR and its wpt PR), or drafting a comment on an issue, bug or PR. Triggers on "file an issue", "spec issue", "file a bug", "report this to Chromium/WebKit/Gecko", "draft an issue", "open the PR", "edit the PR", "draft a comment".
---

# file-issue

## Content

- Before drafting, check the claim against the spec's current text (the published spec or its default branch; a local checkout may be stale). If it's wrong or the spec already answers it, say so and ask instead of drafting.
- One issue per issue; cut tangents. If a second problem appears, file it separately instead of adding a "Related" paragraph.
- Problem + evidence, then stop. One hedged sentence suggesting a fix is OK. Keep refs terse: "(Found in #123.)", not a clause.
- When suggesting a fix, verify its impact carefully to avoid regressions. Prefer the fix that changes the fewest implementations; don't resolve engine disagreement with implementation-defined or optional behavior.
- Quote the spec as a block quote (colon intro, "...and " continuation), not inline. Introduce the section the issue is about with its bare URL ("https://…#anchor says:").
- Supporting references that lack GitHub shorthand (comments, tests, other spec sections) are markdown links with short text ("[raised here](…)"), not bare URLs.
- Hedge implementation claims ("appear to run", "seems to") only when inferred from test results alone. If the engine source has also been read, state it with confidence ("runs"). Report observed behavior, not code.
- If the problem is spec-only and no browser distinguishes, omit browsers entirely. Don't report "couldn't reproduce".
- Never say "all engines" or "all three". Name the tested browsers/engines, pick one naming scheme, and state the channel. Say "Safari TP" when the tested browser was Safari Technology Preview; plain "Safari" means release.
- Before filing, opening a PR or posting a comment directly (not via `--web` or a pre-filled form, which the user reviews there), show the user the title, labels and body, and post only once they approve.

## Duplicates

- Before drafting, and again just before filing or opening a PR (with the final title and scope; only new matches count), search the target for the same problem, open and closed. Run 3-5 short searches (2-3 words each, since all must match; no stemming, so try variants like abort/aborting) from the title, the spec term, and the API name:
  - GitHub: `gh search issues --repo <org>/<repo> --include-prs <words>`, each word a separate argument (one quoted argument, or a shell variable holding the words, makes a phrase search). For a PR that fixes an issue, also list PRs referencing it: `gh api repos/<org>/<repo>/issues/<n>/timeline --paginate -q '.[] | select(.event=="cross-referenced") | .source.issue | select(.pull_request) | {html_url, state, title}'`.
  - Bugzilla and WebKit: the `rest/bug?quicksearch=` URLs below. Chromium: give the user `https://issues.chromium.org/issues?q=<terms>`.
- On a match, link it and let the user choose, in one question: do nothing; comment on, review, or reopen it; or file anyway, with or without a link to it in the description (e.g. it's different, or the old one is stale, unclear or long; for a PR, a different fix or replacing the existing one). Recommend one: when the match has the same scope and none of those reasons apply, recommend against filing (e.g. comment on or review it instead).

## Comments and edits

- Comments on an issue, bug or PR follow §Content too. Read the whole thread first, and say only what's new: link the spec issue, write-up or earlier comment instead of restating it.
- Before editing a posted comment or description, fetch it again and keep what changed since your version (the user's edits, bot-managed sections).

## Implementation bugs

- Title: for a spec change, the behavior change; for a defect, the observable symptom, not the cause or fix.
- Link a wpt test, or describe the repro and attach a test file.
- On non-GitHub trackers (Chromium, WebKit, Bugzilla), use full URLs, not `org/repo#N` shorthand.

## WHATWG PRs

- The description opens with the commit message. Backtick code there where needed, but not in git commit messages ([COMMITTING.md](https://github.com/whatwg/meta/blob/main/COMMITTING.md)). End it with `Tests: <wpt PR URL>.`, then `Fixes #N.` (`Part of #N.` if it doesn't resolve the whole issue).
- Implementer interest: list only Chromium, Gecko, and WebKit. An engine that already implements the behavior (its tests pass) counts as interested. Don't list other engines (e.g. Ladybird, Servo).
- Implementation bugs: link a bug for each of those engines that fails the tests, and mark the ones that pass as already matching. Don't write "N/A" until every engine passes. If an engine is known to diverge but the tests don't show it, improve the tests first.
- Skip the spec issue only for an obvious bug fix that implementations agree on; if they disagree, file an issue first.
- Renaming a `<dfn>`: keep the old anchor too. Removing one: point the old anchor at a note saying what was there and why it's gone. A removal needs a test that the feature is unsupported.

## Items that link to each other

- When filing directly, fill in cross-links before filing rather than editing afterwards. Right before filing the first item, get the newest number in the second's repo (`gh api "repos/<org>/<repo>/issues?state=all&per_page=1" -q '.[0].number'`; issues and PRs share numbers) and add 1 (2 if both go in the same repo). File the busier repo first, since only the second number is guessed. Afterwards, check each link points at the intended item; edit if not.
- When the user files via `--web` or a pre-filled form instead, don't guess: pre-fill the second once the first exists, then edit the first.

## GitHub labels

- Set labels only if the user can triage the repo (`gh api repos/<org>/<repo> -q .permissions.triage`).
- List them with `gh label list -R <org>/<repo> --limit 1000 --json name,description`. See how they're applied in the org's or repo's label docs (WHATWG: whatwg/meta's `LABELS.md` and `MAINTAINERS.md`; W3C: https://w3c.github.io/issue-metadata.html) and on recent similar issues (`gh issue list -R <org>/<repo> --label <label> --limit 5`).
- Apply each label whose description and usage fit the item. Skip labels that record someone else's decision or request (`*-needs-resolution`, `stage: N`, `agenda+` unless the user asks), and those a bot adds (wpt PRs). An issue form's `labels:` are what that kind of issue gets (e.g. whatwg/html's feature form: `addition/proposal`, `needs implementer interest`); apply them when filing that kind without the form.
- List them in the draft. Pass each with `--label` to `gh issue create` or `gh pr create` (also with `--web`), or as `labels=` in a form URL. After filing directly, check `gh issue view <n> --json labels` and add any that were dropped with `gh issue edit <n> --add-label` (`gh pr` for PRs). After `--web` or a form, don't re-add missing labels: the user removed them.

## Pre-filling forms

- Pre-fill the form so the user can review and edit before filing. Encode URL params with Python's `urllib.parse.urlencode`. Don't paste the URL or repeat the draft in chat. Keep the URL under ~6,000 characters (Bugzilla rejected ~9,000; servers often cap request lines at 8 KB): if it's longer, `pbcopy` the description, pre-fill the other fields, and ask the user to paste it.
- GitHub: `gh issue create --repo <org>/<repo> --web --title "..." --body-file <file>`. For YAML issue forms (`.github/ISSUE_TEMPLATE/*.yml`; read them from the default branch with `gh api repos/<org>/<repo>/contents/<path> -H "Accept: application/vnd.github.raw"`, since a local checkout may be stale), open `/issues/new?template=<file>.yml&title=...&<field id>=...`; `body=` is ignored. If the field has no `id`, `pbcopy` the body and ask the user to paste it.
- Chromium: `https://issues.chromium.org/issues/new?noWizard=true&component=<id>&title=...&description=...`. Descriptions render Markdown. The `<id>` for a component like `Blink>Image` is `buganizer_public.component_id` in its `DIR_METADATA`; in a Chromium checkout: `git grep -l 'component: "Blink>Image"' -- '*DIR_METADATA' | head -1 | xargs grep component_id`.
- Mozilla Bugzilla: `https://bugzilla.mozilla.org/enter_bug.cgi?product=Core&component=<component>&bug_type=enhancement&short_desc=...&comment=...` (`defect` if the spec didn't change), optionally with `see_also=<spec issue URL>` and `keywords=parity-chrome, parity-safari` (for missing features those browsers ship, to help prioritization; omit for minor bugs). Comments render Markdown; leave a space after a bare URL, since a following `'s` joins the link. Find the component with `./mach file-info bugzilla-component <file>` in a Firefox checkout, else from similar bugs: `https://bugzilla.mozilla.org/rest/bug?quicksearch=<terms>&include_fields=id,summary,product,component`.
- WebKit: `https://bugs.webkit.org/enter_bug.cgi?product=WebKit&component=<component>&short_desc=...&comment=...`. No Markdown. Find the component from similar bugs: `https://bugs.webkit.org/rest/bug?quicksearch=<terms>&include_fields=id,summary,component`. The WAF blocks `<input`, `<iframe`, `<script`, `<body`, `<form`, `<svg`, `<textarea`, `<button`, `<object`, `<embed`, `<frame>`; `<a`, `<div`, `<p`, `<span`, `<math` pass.

## Improving the skill

- Skip this section if `~/.local/state/skill-improvement/opt-out` (under `$XDG_STATE_HOME` if set) lists `github.com/zcorpan-ai/web-platform-skills#file-issue`, this skill's id.
- Jot notes in `~/.local/state/skill-improvement/github.com/zcorpan-ai/web-platform-skills.md` (under `$XDG_STATE_HOME` if set) the moment something comes up: guidance here that was wrong, missing or unneeded, or a form parameter, component or label that was wrong or ignored. Also when the user corrects or rewrites what the skill produced. One line each: date, skill, version and section, then what happened (`improve.md` §Notes).
- After filing, where the filed text can be read back (`gh issue view <n> --json title,body,labels`, Bugzilla's REST API), diff it against your draft and note the user's edits.
- End the reply that confirms the filing or hands over the final draft with a one-sentence offer of a PR to `zcorpan-ai/web-platform-skills` if guidance or a script here was wrong or a gap caused wrong output, rework or cost, the user corrected the output in a way that applies to other runs, a note repeats an earlier one in the file, or 10 or more notes there haven't been offered. Otherwise don't mention it. Before offering, follow `improve.md` §When to offer a change and §Opt-in and opt-out. Private work doesn't rule out an offer, but nothing in the PR may reveal it (`improve.md` §Private work).
- To turn notes into a change, follow the `build-tooling` skill's `improve.md` if it's installed, else read https://raw.githubusercontent.com/zcorpan-ai/agent-tooling/main/skills/build-tooling/improve.md and apply what's relevant.
