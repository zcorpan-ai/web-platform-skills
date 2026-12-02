# Read-only interaction helpers for change.steps() or a custom compare.py: accept a cookie consent
# dialog, and find embedded video and audio player iframes to click into.
# - Consent: accepting loads embeds and other content gated on consent (from an EU IP many pages
#   show a dialog), but also more ad and tracking code; rejecting leaves gated embeds blocked. Which
#   one is the user's call at kickoff. Do the same in every setup, before measuring. The click is a
#   script click (el.click()), which gives the page no user activation, so activation-gated
#   behavior (autoplay, popups) is the same as without it. Record what was clicked per visit.
# - Player frames: an allowlist of player embed URLs, so ads are never clicked.
# accept_selenium(driver) / await accept_playwright(page) return what was clicked, or None.

# Known consent platforms by selector, then a button labeled accept/agree/allow all (several
# languages) inside a container that looks like a consent banner (id, class or label, or fixed or
# sticky). Searches open shadow roots too. Returns the name of what was clicked, or null.
CONSENT_JS = r"""() => {
  const KNOWN = [
    ['onetrust', '#onetrust-accept-btn-handler'],
    ['cookiebot', '#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll, #CybotCookiebotDialogBodyButtonAccept'],
    ['didomi', '#didomi-notice-agree-button'],
    ['quantcast', '.qc-cmp2-summary-buttons button[mode=primary]'],
    ['usercentrics', '[data-testid=uc-accept-all-button]'],
    ['trustarc', '#truste-consent-button'],
    ['google-fc', '.fc-cta-consent'],
    ['cookieyes', '.cky-btn-accept'],
    ['complianz', '.cmplz-accept'],
    ['borlabs', '[data-borlabs-cookie-accept-all], ._brlbs-btn-accept-all'],
    ['iubenda', '.iubenda-cs-accept-btn'],
    ['osano', '.osano-cm-accept-all'],
    ['klaro', '.cm-btn-accept-all'],
    ['axeptio', '#axeptio_btn_acceptAll'],
    ['moove', '.moove-gdpr-infobar-allow-all'],
    ['cookie-notice', '#cn-accept-cookie'],
    ['cookiefirst', '[data-cookiefirst-action=accept]'],
    ['termly', '[data-tid=banner-accept]'],
    ['youtube', 'button[aria-label^="Accept all" i], button[aria-label^="Acceptera alla" i]'],
  ];
  const ACCEPT = /^\s*(accept( all| all cookies| cookies)?|allow( all)?( cookies)?|agree( and (close|continue))?|i agree|i accept|got it|ok(ay)?|acceptera( alla)?( cookies)?|godkänn( alla)?( cookies)?|tillåt alla( cookies)?|jag godkänner|alle akzeptieren|akzeptieren|zustimmen|alle zulassen|tout accepter|accepter( et fermer)?|j'accepte|aceptar( todo| todas)?|accetta( tutto| tutti)?|accetto|alles accepteren|accepteren|akceptuję|zgadzam się|aceitar( todos)?|hyväksy( kaikki)?|godta( alle)?|accepter alle|tillad alle)\s*[.!]?\s*$/i;
  const CONTAINER = /cookie|consent|gdpr|cmp|privacy|banner|notice/i;
  const visible = el => { const r = el.getBoundingClientRect(); const st = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && st.visibility !== 'hidden' && st.display !== 'none'; };
  const roots = [document];
  for (let i = 0; i < roots.length && i < 50; i++)
    for (const el of roots[i].querySelectorAll('*')) if (el.shadowRoot) roots.push(el.shadowRoot);
  for (const [name, sel] of KNOWN)
    for (const root of roots) { const el = root.querySelector(sel); if (el && visible(el)) { el.click(); return name; } }
  for (const root of roots)
    for (const el of root.querySelectorAll('button, [role=button], a[href="#"], a:not([href]), input[type=button], input[type=submit]')) {
      const label = (el.innerText || el.value || el.getAttribute('aria-label') || '').trim();
      if (!label || label.length > 40 || !ACCEPT.test(label) || !visible(el)) continue;
      let c = el, hit = false;
      for (let d = 0; c && d < 8; d++, c = c.parentElement || (c.getRootNode && c.getRootNode().host)) {
        const id = (c.id || '') + ' ' + (typeof c.className === 'string' ? c.className : '') + ' ' + (c.getAttribute && (c.getAttribute('aria-label') || '') || '');
        const pos = c.nodeType === 1 ? getComputedStyle(c).position : '';
        if (CONTAINER.test(id) || pos === 'fixed' || pos === 'sticky') { hit = true; break; }
      }
      if (hit) { el.click(); return 'generic'; }
    }
  return null;
}"""

# Iframes that host consent dialogs (Sourcepoint and similar).
CONSENT_FRAMES = ('iframe[id^="sp_message_iframe"], iframe[src*="consent"], iframe[src*="cmp"], '
                  'iframe[title*="consent" i], iframe[title*="privacy" i]')

# Embedded video and audio players (never ads: only these match).
PLAYER_FRAMES = (r'^https?://(player\.vimeo\.com/video/|(www\.)?youtube(-nocookie)?\.com/embed/|'
    r'(www\.)?dailymotion\.com/embed/|geo\.dailymotion\.com/player|players\.brightcove\.net/|'
    r'(cdn\.jwplayer\.com|content\.jwplatform\.com)/players/|fast\.wistia\.(net|com)/embed/|'
    r'iframe\.mediadelivery\.net/embed/|player\.twitch\.tv/|embed\.ted\.com/|w\.soundcloud\.com/player|'
    r'bandcamp\.com/EmbeddedPlayer|(www\.)?mixcloud\.com/widget|player\.simplecast\.com/|'
    r'embed\.podcasts\.apple\.com/|html5-player\.libsyn\.com/|(www\.)?buzzsprout\.com/|'
    r'open\.spotify\.com/embed|player\.megaphone\.fm/|omny\.fm/.*/embed|iframe\.videodelivery\.net/|'
    r'customer-[a-z0-9]+\.cloudflarestream\.com/|play\.vidyard\.com/|streamable\.com/e/|'
    r'rumble\.com/embed/|(www\.)?loom\.com/embed/)')
# Function expression given PLAYER_FRAMES: up to 2 visible player iframes of at least 200x100.
FRAMES_JS = """(re) => Array.from(document.querySelectorAll('iframe')).filter(f => {
  const r = f.getBoundingClientRect(); return new RegExp(re, 'i').test(f.src) && r.width >= 200 && r.height >= 100;
}).slice(0, 2)"""


def accept_selenium(driver):
    from selenium.webdriver.common.by import By
    try:
        got = driver.execute_script(f'return ({CONSENT_JS})()')
        if got:
            return got
        for fr in driver.find_elements(By.CSS_SELECTOR, CONSENT_FRAMES)[:3]:
            try:
                driver.switch_to.frame(fr)
                got = driver.execute_script(f'return ({CONSENT_JS})()')
            finally:
                driver.switch_to.default_content()
            if got:
                return 'frame:' + got
    except Exception:
        try:
            driver.switch_to.default_content()
        except Exception:
            pass
    return None


async def accept_playwright(page):
    try:
        got = await page.evaluate(CONSENT_JS)
        if got:
            return got
        for h in (await page.query_selector_all(CONSENT_FRAMES))[:3]:
            fr = await h.content_frame()
            if fr:
                got = await fr.evaluate(CONSENT_JS)
                if got:
                    return 'frame:' + got
    except Exception:
        pass
    return None
