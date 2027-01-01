---
name: browser-source
description: Use when finding or citing the code in Gecko, Chromium, WebKit, or Ladybird that implements some web platform behavior, e.g. to explain a measured browser difference, check whether an engine matches a spec step, or link engine code in a spec issue or bug. Triggers on "find the code in Gecko/Chromium/WebKit", "where does Firefox/Chrome/Safari do X", "why does this browser do X", "searchfox", "Chromium Code Search".
---

# browser-source

## Finding code

- Start from the spec: engines cite spec URLs in comments (Ladybird nearly always), so grep for the section's anchor. For Gecko, `searchfox-cli --spec-refs '<url>'` (see the `webspec-index` skill).
- Prefer a local checkout and `git grep`; otherwise Searchfox (Gecko), Chromium Code Search, and GitHub (WebKit, Ladybird).
- For several engines, run one subagent per engine in parallel. Give each the scenario and the measured result, and ask for the first check that fires, short excerpts, and pinned permalinks.
- Read at a commit (`git show <sha>:<path>`), not the working tree; local edits and sparse checkouts shift or hide lines.

## Citing code

- Pin links to a commit, by its full 40-character SHA (short ones can be ambiguous):
  - Gecko: `https://github.com/mozilla-firefox/firefox/blob/<sha>/<path>#L<a>-L<b>`
  - Chromium: `https://source.chromium.org/chromium/chromium/src/+/<sha>:<path>;l=<n>`
  - WebKit: `https://github.com/WebKit/WebKit/blob/<sha>/<path>#L<a>-L<b>`
  - Ladybird: `https://github.com/LadybirdBrowser/ladybird/blob/<sha>/<path>#L<n>`
- Re-read every cited line at that commit yourself before using a subagent's citation.
- Separate the check that fires in the scenario from backstops that only matter in other cases, and say which is which. Trace a grep hit to the branch that decides the behavior; hits in metrics, logging or tests don't count.
- Read each engine's code before saying "both", "neither" or "no engine".
- In prose, name the function and link it; describe what the check does instead of pasting code.
- State what was read in source plainly. Hedge what was inferred, such as a path traced by reading but not run.

## Comparing with the spec

- Before calling an engine divergent, check whether the spec leaves the step to the user agent ("may", "intends to", "implementation-defined"). If it does, the engine conforms, and the issue is the spec path a conforming UA can still reach.

## Improving the skill

- Skip this section if `~/.local/state/skill-improvement/opt-out` (under `$XDG_STATE_HOME` if set) lists `github.com/zcorpan-ai/web-platform-skills#browser-source`, this skill's id.
- Jot notes in `~/.local/state/skill-improvement/github.com/zcorpan-ai/web-platform-skills.md` (under `$XDG_STATE_HOME` if set) the moment something comes up: guidance here that was wrong, missing or unneeded, a search or permalink recipe that failed, or a lookup the skill could have saved. Also when the user corrects or rewrites what the skill produced. One line each: date, skill, version and section, then what happened (`improve.md` §Notes).
- End the reply that delivers the result with a one-sentence offer of a PR to `zcorpan-ai/web-platform-skills` if guidance or a script here was wrong or a gap caused wrong output, rework or cost, the user corrected the output in a way that applies to other runs, a note repeats an earlier one in the file, or 10 or more notes there haven't been offered. Otherwise don't mention it. Before offering, follow `improve.md` §When to offer a change and §Opt-in and opt-out. Private work doesn't rule out an offer, but nothing in the PR may reveal it (`improve.md` §Private work).
- To turn notes into a change, follow the `build-tooling` skill's `improve.md` if it's installed, else read https://raw.githubusercontent.com/zcorpan-ai/agent-tooling/main/skills/build-tooling/improve.md and apply what's relevant.
