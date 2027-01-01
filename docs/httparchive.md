# Web compat research with the `httparchive` skill

The `httparchive` skill helps an AI agent answer "how many pages use this?" and "is this spec or
browser change web compatible?", and the `httparchive-qa` skill "does this implementation match the
others?" It finds the pages in public crawl data: Common Crawl is free but only has HTML, while HTTP
Archive's billed BigQuery tables also have each page's scripts and CSS, Chrome use counters that
pick out the few pages among millions that hit a code path, custom metrics, and popularity ranks. It
then loads a sample in a real browser in each setup, reviews the differences, and writes it all up
in a reproducible git repo you can publish.

## Where the data comes from

**Chrome UX Report (CrUX).** Chrome users who opt in to usage statistics reporting and sync their
history send anonymized data about the sites they visit, and Google publishes it monthly as
[CrUX](https://developer.chrome.com/docs/crux/methodology). A site is included only if it's
publicly discoverable (indexable, as for search engines) and has enough visitors. CrUX also gives
each site a coarse popularity rank: top 1k, 10k, 100k, 1M, and so on. Intranets, logged-in-only
pages, Chrome on iOS, and other Chromium browsers aren't in it.

**HTTP Archive.** Each month, [HTTP Archive](https://httparchive.org/) takes the CrUX site list
(in the 2026-10-01 crawl, 15.4 million sites on mobile and 11.7 million on desktop) and loads each
site's home page (the "root page") and one additional page linked from it in Chrome: once as
desktop, once as emulated mobile. It loads them from US datacenters, logged out, with an empty
cache, and doesn't click or type anything. For each page it stores the responses (HTML, scripts,
CSS), which Chrome use counters fired, the output of custom metrics (scripts run on the page after
load), and more. It's all in a public BigQuery dataset; see [har.fyi](https://har.fyi/) and the
Web Almanac's [methodology](https://almanac.httparchive.org/en/2025/methodology).

**Use counters.** Browsers count how often features are used. A use counter is a line of engine
code that fires when a code path runs; Chrome publishes each counter's rate as "% of page loads" on
[chromestatus](https://chromestatus.com/metrics/feature/popularity). When a counter matches the
change, HTTP Archive lists which crawled pages hit it, which is the cheapest way to find affected
pages. Firefox has its own counters too.

**Common Crawl.** [Common Crawl](https://commoncrawl.org/) is a nonprofit that crawls billions of
URLs (not only home pages) and publishes the raw responses as WARC files anyone can download, free
and without an account. It has no popularity ranks or use counters, only the responses, and it
doesn't fetch the scripts and CSS a page loads, so it can't find patterns that live there. The skill
uses a random sample of WARCs (12 files, about 12 GB and 250k pages) to try out searches for free
before spending money on HTTP Archive. It asks before downloading the first sample or extending it
for a rare pattern, and offers to delete the extension when done.

## How a research run goes

1. You describe the change and, if you know, how to find affected pages: a use counter, or a
   pattern in markup, CSS or scripts (see Prompting below).
2. The agent finds candidate pages: by use counter in HTTP Archive, or for patterns by scanning
   Common Crawl first and then running one HTTP Archive query for counts and popularity ranks.
3. Before the long part of the run, while you're there, the agent tries the queries at small scale
   (a dry run shows how much data each would read), checks that it can drive each browser and switch
   the change, gets anything only you can do out of the way (a build, enabling a browser driver),
   and asks you once about scope and a budget for the whole run, with a rough guess of how long it
   will take. After that it runs to the end without stopping, except for a query over the budget or
   early results that already rule the change out. A status page it opens in your browser shows the
   current step, the time left, and the findings so far.
4. It loads the pages live: today's behavior twice (to see what changes on its own, like ads and
   carousels) and with the change once. The change comes from a browser flag or pref, a build you
   provide, or by rewriting the page. It records JS errors, console messages, layout, and
   full-page screenshots.
5. Pages that differ are reviewed by eye and rated broken, worse, no visible change, improved, and
   so on. If the change only alters what scripts see, it can also trace what scripts do with the
   changed results.
6. It extrapolates from the sample to the whole crawl, per popularity bucket.
7. Everything goes in a git repo made from the skill's template: queries, results, scripts, review
   images, and a README. A pre-commit hook checks that nothing that identifies you (your IP or
   location, which live pages can show) gets committed, and no images of adult pages: those are
   marked "nsfw" and get a minimal repro test instead.
8. The agent drafts a comment for the spec issue or bug. When you're happy with it and ask, it
   creates the GitHub repo, pushes and posts the comment, or gives you the command to create the
   repo if its token can't.
   If the run hit something the skill got wrong or should have said, the agent offers a PR to
   improve the skill with the general lessons. For research you haven't published, the PR says
   nothing about it, and you see the full text before it's pushed.

## QA runs

The `httparchive-qa` skill tests an implementation instead of a change: one browser's
implementation of a feature against other browsers', a flag or pref, a new build, or a polyfill or
extension against native support. Start it with "httparchive qa for &lt;feature>", plus any details
you care about (browsers, pages, budget, how long to run).

Before anything long runs, the agent finds where the feature is used and which libraries are behind
it, checks that it can drive each browser, and runs a first small query. Then it asks you once
about scope, with defaults: browsers and channels (including the candidate with the feature turned
off, to tell the feature's bugs from other differences), which pages, which interactions, a budget
for the whole run, and an effort level, with a rough guess of how long it will take. After that it
can run for hours without you.

It loads the pages in every setup, reruns the ones that differ, and writes local test pages for
patterns it finds in the pages' code. Once a cause is known it moves on to new pages rather than
digging deeper, and it doesn't propose fixes unless you ask. Each cause becomes a finding in the
repo, ready to file: what's wrong, a minimal test case with results per browser, the engine code and
spec steps, how many pages it affects, and existing reports. Problems in what the feature builds on
(such as the engine's navigation or loading code, or the browser automation) are listed separately.
When you ask, it files one issue per finding.

## Prompting

Both styles work: a detailed prompt up front, or a short one that you steer as it goes. The agent
asks before anything billed or outward-facing (BigQuery queries, pushes, posts).

A detailed prompt covers:

- The change, precisely: what behaves differently and which cases are affected.
- How to find affected pages: a use counter, a custom metric, or a pattern to search for in
  markup, CSS or scripts.
- How to turn the change on and off, and in which browser: a flag or pref, a build to make or use,
  or how to emulate it.
- The budget: a per-query or total cap.

The agent picks defaults for the rest (crawl date, desktop or mobile, sample size); mention them
only if you have a preference.

A short prompt like "run httparchive analysis for &lt;issue>; there's no use counter, search
response bodies for X" also works. The agent works out the rest from the issue and keeps going until
it needs you, such as to approve the first billed query or to provide a browser build. Correct
course along the way if its choices don't match what you want.

## Examples

Research made with the `httparchive` skill:

| Question | How |
|---|---|
| Can `<form name=createElement>` and similar stop shadowing `document`'s methods and other inherited properties, not just its attributes? | Found pages via a Chrome use counter, then compared Firefox Nightly with its pref off and on.<br>[Repo](https://github.com/zcorpan/document-shadowing-compat-10687), [comment](https://github.com/whatwg/html/issues/10687#issuecomment-6492266222). |
| Can the HTML parser treat `<noscript>` the same in every document, based only on whether JavaScript is enabled? | Chrome use counters, random and top-ranked samples, and a patched Firefox build that switches between the behaviors.<br>[Repo](https://github.com/zcorpan/noscript-compat-10879), [comment](https://github.com/whatwg/html/issues/10879#issuecomment-6440928253). |
| Can `style`, `script`, `title` and similar parse the same inside SVG/MathML as in HTML, to prevent a class of XSS? | Compared several parser variants, using a patched html5lib and a Firefox build.<br>[Repo](https://github.com/zcorpan/foreign-rawtext-compat-11397), [comment](https://github.com/whatwg/html/issues/11397#issuecomment-6454458598). |
| What breaks if browsers remove XSLT? | Use counters, plus Chrome Canary with XSLT on and off.<br>[Repo](https://github.com/zcorpan/xslt-compat-11523), [comment](https://github.com/whatwg/html/issues/11523#issuecomment-6263966715). |
| Do the XSLT polyfill extensions render those pages like native XSLT? | Ran the same pages in Chrome Canary and Firefox Nightly with native XSLT, and with it off and the extension installed; filed the bugs found in the polyfill, the extension, and Firefox.<br>[Repo](https://github.com/zcorpan/xslt-compat-11523#5-xslt-polyfill-extensions), [comment](https://github.com/whatwg/html/issues/11523#issuecomment-6540232318). |
| What changes if an image chosen by `srcset` `w` descriptors always gets `sizes` as its natural width, even when `w` doesn't match the file's real width? | Started from an HTTP Archive custom metric, then emulated the new rule in Chrome.<br>[Repo](https://github.com/zcorpan/sizes-compat-3981), [comment](https://github.com/whatwg/html/issues/3981#issuecomment-6055848216). |
| Can Firefox remove the nonstandard IndexedDB `mozGetAll`? | Searched response bodies for the name, separated real code from minifiers' name lists, and tested a Firefox build with it removed.<br>[Repo](https://github.com/zcorpan/mozgetall-compat-1577227), [comment](https://bugzilla.mozilla.org/show_bug.cgi?id=1577227#c11). |
| Can a focused form control keep focus when it becomes disabled, instead of losing it? | A hard one to measure: the change only shows when someone interacts with the page, so no use counter or crawl sees it. Searched Common Crawl and HTTP Archive bodies for scripts that disable a control from a key or focus handler, then typed into the matching live pages in a local Firefox build with the change off and on. That surfaced an unanticipated case on under 0.01% of pages, where a second Enter repeats the page's action, plus a variant that avoids it.<br>[Repo](https://github.com/zcorpan/disabled-focus-compat), [comment](https://github.com/whatwg/html/issues/13159#issuecomment-6635141079). |

QA runs made with the `httparchive-qa` skill:

| Question | How |
|---|---|
| Does Firefox Nightly's Navigation API behave like Chrome Canary's and Safari TP's on the pages that use it? | Scanned HTTP Archive's 10k-page sample for the libraries using it, ran those pages in each browser and in Firefox with the API off, and tested library patterns locally; found a Firefox crash, two spec issues, and WebDriver bugs that affect what Firefox tests see.<br>[Repo](https://github.com/zcorpan/navigation-api-qa), issues: [whatwg/html#13172](https://github.com/whatwg/html/issues/13172), [whatwg/html#13173](https://github.com/whatwg/html/issues/13173), [bug 2088099](https://bugzil.la/2088099), [bug 2088100](https://bugzil.la/2088100), [bug 2088101](https://bugzil.la/2088101). |

## What you need

- An agent with the skills installed, such as Claude Code with this plugin (see
  [Install](../README.md#install)).
- An environment that limits what the agent can reach. Runs load arbitrary websites, and only the
  environment, not the skill's rules, stops an agent that page content has steered. Don't run them
  in your everyday account with all your credentials, or with permission checks skipped
  (`--dangerously-skip-permissions`) or left to auto mode alone. Best is a VM for all agent work
  that holds only scoped credentials: per-owner fine-grained GitHub tokens that can't push or merge
  upstream, and the service account below. At least, use a separate OS user with no SSH agent and
  no GitHub token (or a read-only one), and publish from your normal shell. See
  [Recommended environment](httparchive-security.md#recommended-environment). At the start of a
  run, the skill warns about credentials the session shouldn't have.
- For HTTP Archive: a Google Cloud project with billing enabled, and the
  [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), which includes `bq`. Authenticate
  as a service account with only `roles/bigquery.jobUser` on the project, not with
  `gcloud auth login` as yourself: the session can use any account gcloud holds. Create it and its
  key from your own shell (or ask your organization's admins), then activate it where the agent
  runs, in a gcloud configuration of its own when that isn't a VM:

  ```sh
  export CLOUDSDK_CONFIG=~/.config/gcloud-httparchive  # outside a VM
  gcloud auth activate-service-account --key-file=key.json
  gcloud config set project <project>
  ```

  Set the BigQuery custom quotas "Query usage per day" and "Query usage per day per user": they
  are the only hard cap on spend, including for a leaked key. BigQuery bills by data read, not rows
  returned: on demand, $6.25 per TiB at the time of writing, with the first TiB each month free
  ([pricing](https://cloud.google.com/bigquery/pricing)). Use counters for all root pages in one
  crawl are about 0.1 TiB (under $1); searching every response body in one crawl is about 200 TiB
  (over $1,000), which is why the skill tries searches on Common Crawl and HTTP Archive's 10k-page
  sample tables first. Tell the agent your budget; it caps every query and shows the size and cost
  before running it.
- Python 3. The agent sets up a virtual environment for the scripts.
- The browsers to test in, such as Chrome Canary, Firefox Nightly or Safari Technology Preview, or
  your own engine build with the change. The scripts drive them with Playwright (Chromium) or
  Selenium (Firefox and Safari), installed in the virtual environment; no browser MCP server is
  needed. Safari TP needs a one-time setup on macOS: run its `safaridriver --enable`
  (`/Applications/Safari Technology Preview.app/Contents/MacOS/safaridriver --enable`, which asks
  for your password) and allow remote automation in its developer settings. The agent checks these
  before a long run, since remote automation can turn off again after an update.
- For mobile: Chrome emulates the crawl's mobile client (screen size, user agent, touch). Firefox
  and Safari can't be emulated the same way: the agent can approximate Firefox on desktop with
  prefs, or drive Firefox for Android on a device or emulator; for WebKit it uses Safari in the iOS
  Simulator, which needs Xcode with an iOS runtime installed (release Safari, not TP).
- Optionally, disk space for Common Crawl WARCs (about 1 GB each; more than 12 only for rare patterns).

## Limits

- The crawl is mostly home pages. Deep links, feeds, logged-in apps, and intranets are missing or
  underrepresented. Chrome's field rates include them, so a field rate much higher than the crawl's
  may mean the crawl undercounts, or that the feature is on a few heavily used pages (field rates
  count page loads, not pages).
- Pages are only loaded. Breakage that needs clicks, typing, or form submission isn't seen unless
  you ask for it to be tested.
- Live pages change after they're crawled, and they can differ by country.
- Emulated mobile isn't the same as a phone: desktop Firefox with mobile prefs keeps desktop
  defaults, and sites can tell emulation apart. Safari TP runs one page at a time, so Safari runs
  take longest.
- Results come from a sample: 0 broken out of 150 doesn't mean 0 on the web.
- Pages can contain text aimed at AI agents, and live pages can be malicious. The agent's defenses
  aren't guarantees; see [security](httparchive-security.md) for what is enforced and a recommended
  environment, and [privacy](httparchive-privacy.md) for what a published repo can reveal.
- Agents make mistakes. Look at the repo and the review images before relying on the conclusion.
