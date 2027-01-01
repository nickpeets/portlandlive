"""
Headless-browser fetch tier for bot-walled venue sites.

WHY THIS EXISTS
A Sep 2026 survey of all 36 scraper sources found only two behind a
JavaScript bot challenge -- but they're two that matter to the site's core
audience: The Goodfoot (Cloudflare, anchors the jam scene) and Music
Millennium (AWS WAF, in-store shows). Both challenge EVERY path, including
REST APIs and iCal feeds, and full browser-like headers don't pass. The only
thing that passes is a real browser executing the challenge JavaScript.

WHAT IT IS NOT
The primary fetch path. scrape_venues.fetch() (plain requests) stays the
default for the 34 open sources. This is opt-in per source via
{"walled": True} in SOURCES, and is deliberately slow, heavy, and isolated:
one Chromium launch per walled source, hard timeouts, and any failure raises
so the per-venue isolation in scrape_all() logs it and moves on -- exactly
like a ChallengeError from the plain path.

THE TRICK
Once a browser has passed the challenge, its cf_clearance cookie is good for
the whole session -- so a SECOND navigation in the same context to a JSON
endpoint (e.g. WordPress's /wp-json/tribe/events/v1/events) returns clean
JSON with no challenge. That means the walled-venue parsers get structured
data, not rendered HTML to scrape. fetch_headless_json() does exactly that.

DEPENDENCY
    pip install playwright && playwright install chromium --with-deps
The CI workflow installs this. Locally, the same two commands.
"""
import json
import re
import time


class HeadlessUnavailable(Exception):
    """playwright isn't installed -- surfaced as a WARN like any other failure."""


class HeadlessChallengeError(Exception):
    """The browser never got past the challenge within the time budget.
    .page_html carries what the browser was looking at (for og/health)."""
    page_html = ""


_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36")

# Titles the challenge pages use while they're still working. If the page
# still has one of these after the wait, the challenge didn't clear.
_CHALLENGE_TITLES = ("just a moment", "attention required", "checking your browser",
                     "verifying you are human", "access denied",
                     # Nov 28 2026: SiteGround's bot check (Realm, Vancouver
                     # Elks) is titled "One moment, please..." and solves a
                     # proof-of-work in a few seconds, then reloads. Without
                     # this the browser tier read the check page straight
                     # away (Realm "browser: 0 rows", Elks "JSONDecodeError").
                     "one moment",
                     # Nov 29 2026: Realm's browser tier still read 0 rows
                     # after the "one moment" wait -- SiteGround's fallback
                     # when the proof-of-work isn't accepted is a captcha page.
                     "robot challenge", "sgcaptcha", "captcha")


# ---- A window, when a wall wants one (Sep 24 2026) --------------------------
# The Goodfoot's Cloudflare check stopped clearing for any headless browser
# (25 s of "Just a moment..."), yet a WINDOWED Chromium on a fake screen
# clears it in one second. So a walled source can ask for headed=True: if a
# display is available (DISPLAY set, or Xvfb on the machine -- Playwright's
# --with-deps installs it) the browser gets a window on it; otherwise it
# falls back to the headless launch and the caller finds out the usual way.
import os, shutil, subprocess


class _Display:
    def __init__(self):
        self.proc = None
        self.prev = os.environ.get("DISPLAY")

    def __enter__(self):
        if self.prev:
            return self
        xvfb = shutil.which("Xvfb")
        if not xvfb:
            return self
        for n in (99, 98, 97, 96):
            if os.path.exists(f"/tmp/.X{n}-lock"):
                continue
            self.proc = subprocess.Popen([xvfb, f":{n}", "-screen", "0", "1366x900x24", "-nolisten", "tcp"],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.environ["DISPLAY"] = f":{n}"
            time.sleep(0.8)
            if self.proc.poll() is None:
                return self
            self.proc = None
        return self

    @property
    def ok(self):
        return bool(os.environ.get("DISPLAY"))

    def __exit__(self, *a):
        if self.proc is not None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except Exception:
                pass
        if self.prev is None:
            os.environ.pop("DISPLAY", None)
        else:
            os.environ["DISPLAY"] = self.prev


def _launch_headed(p):
    return p.chromium.launch(
        headless=False,
        args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
    )


def _launch(p):
    # Not the default headless mode: Cloudflare fingerprints it. Chromium's
    # newer headless ("--headless=new") presents a normal browser surface and
    # clears the managed challenge in practice. --disable-blink-features hides
    # the navigator.webdriver flag that the challenge script checks first.
    return p.chromium.launch(
        headless=True,
        args=["--headless=new",
              "--disable-blink-features=AutomationControlled",
              "--no-sandbox"],
    )


TIMEZONE = "America/Los_Angeles"   # build_city.set_clock swaps it for a city in another time zone


def _new_context(browser, ua=_UA):
    # ua=None keeps the browser's own user agent (Nov 10 2026). The fixed
    # _UA says Chrome/128 while the runner installs the newest Chromium, so
    # its client hints (sec-ch-ua) name a different version -- a mismatch
    # Cloudflare can score as a bot. The native UA is always consistent.
    kw = {"user_agent": ua} if ua else {}
    return browser.new_context(
        **kw,
        viewport={"width": 1366, "height": 900},
        locale="en-US",
        timezone_id=TIMEZONE,
    )


# Markers in the BODY of a challenge page, for responses that have no <title>
# at all -- a JSON endpoint, for instance, which is exactly what we want back.
_CHALLENGE_BODY = ("just a moment", "cf-challenge", "challenge-platform",
                   "checking your browser", "verifying you are human",
                   "request is being verified", "sgcaptcha")


def _looks_challenged(page):
    # Nov 29 2026: still parked on SiteGround's check URL
    # (/.well-known/sgcaptcha/?r=/events/) means it hasn't cleared, whatever
    # the title says.
    try:
        if "/.well-known/sgcaptcha" in (getattr(page, "url", "") or ""):
            return True
    except Exception:
        pass
    try:
        title = (page.title() or "").strip().lower()
    except Exception:
        return True   # mid-navigation (the check page reloading itself)
    if title:
        return any(t in title for t in _CHALLENGE_TITLES)
    # No title. Real content with no title is normal for JSON/text responses;
    # a challenge page always has one. Confirm via the body to be safe.
    try:
        body = (page.inner_text("body") or "")[:2000].lower()
    except Exception:
        return True   # nothing rendered yet
    if not body.strip():
        return True   # still blank -- keep waiting
    return any(m in body for m in _CHALLENGE_BODY)


def _wait_out_challenge(page, budget_s):
    """Poll until the page stops looking like a challenge page. An empty
    title is NOT a failure by itself -- JSON responses have no title."""
    deadline = time.time() + budget_s
    while time.time() < deadline:
        if not _looks_challenged(page):
            return
        time.sleep(1.0)
    err = HeadlessChallengeError(
        f"challenge did not clear within {budget_s}s (title={page.title()!r})")
    try:
        err.page_html = page.content()
    except Exception:
        pass
    raise err


def fetch_headless(url, wait_s=25, settle_s=2, headed=False, ua=_UA, click_next="", times=0, frames=False, grab="", busy=""):
    """Rendered HTML of `url` after the bot challenge clears. headed=True asks
    for a windowed browser (Sep 29 2026: Realm's fallback ran headless)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise HeadlessUnavailable("playwright not installed") from e

    with _Display() as disp, sync_playwright() as p:
        use_window = headed and disp.ok
        if headed and not use_window:
            print("  note: no display for a windowed browser (Xvfb missing); trying headless")
        browser = _launch_headed(p) if use_window else _launch(p)
        try:
            ctx = _new_context(browser, ua)
            page = ctx.new_page()
            answers = []   # grab: keep the data answers the page itself loads from addresses matching this pattern
            if grab:
                page.on("response", lambda r: answers.append(r) if re.search(grab, r.url) else None)
            page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            _wait_out_challenge(page, wait_s)
            time.sleep(settle_s)

            def drawn():   # busy: the placeholder a slow calendar shows until its next month arrives (Donn's Depot, Jan 1 2027)
                if busy:
                    try:
                        page.wait_for_selector(busy, state="detached", timeout=45_000)
                    except Exception as e:
                        print(f"  note: headless: the page was still loading after 45s ({type(e).__name__})")
            drawn()
            out = [page.content()]
            # A month calendar shows one month: press its own "next" button `times` times and keep each page.
            for _ in range(times if click_next else 0):
                try:
                    page.click(click_next, timeout=10_000)
                except Exception as e:
                    print(f"  note: next-month button failed ({type(e).__name__}); kept {len(out)} month(s)")
                    break
                time.sleep(settle_s)
                drawn()
                out.append(page.content())
            if frames:   # an embedded calendar (White Horse) lives in its own frame, outside page.content()
                for f in page.frames[1:]:
                    try:
                        out.append(f"<!-- frame {f.url[:300]} -->\n" + f.content())
                    except Exception:
                        pass
            for r in answers:
                try:
                    out.append('<script type="application/json" class="grabbed">' + r.text().replace("</", "<\\/") + "</script>")
                except Exception as e:
                    print(f"  note: headless: an answer could not be read ({type(e).__name__})")
            return "\n".join(out)
        finally:
            browser.close()


def fetch_headless_json(entry_url, json_url, wait_s=25, headed=False, ua=_UA,
                        html_out=None):
    """Clear the challenge on `entry_url`, then read `json_url` in the same
    session and return the parsed JSON. This is the preferred path: the
    walled venue's own API, reached with the clearance cookie the browser
    just earned. headed=True asks for a windowed browser (see _Display)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise HeadlessUnavailable("playwright not installed") from e

    with _Display() as disp, sync_playwright() as p:
        use_window = headed and disp.ok
        if headed and not use_window:
            print("  note: no display for a windowed browser (Xvfb missing); trying headless")
        browser = _launch_headed(p) if use_window else _launch(p)
        try:
            ctx = _new_context(browser, ua)
            page = ctx.new_page()
            page.goto(entry_url, wait_until="domcontentloaded", timeout=45_000)
            _wait_out_challenge(page, wait_s)
            # The cleared entry page itself, for callers with an HTML fallback
            # (Goodfoot's events list carries JSON-LD) if the API is walled.
            if isinstance(html_out, list):
                try:
                    html_out.append(page.content())
                except Exception:
                    pass
            # Same context, so cf_clearance rides along. The JSON endpoint
            # returns raw JSON text in the body; if it's ALSO challenged the
            # title check catches it.
            resp = page.goto(json_url, wait_until="domcontentloaded", timeout=45_000)
            _wait_out_challenge(page, wait_s)
            return _json_from_page(page, resp)
        finally:
            browser.close()


def _json_from_page(page, resp=None):
    """Parse the JSON a browser tab is showing. Nov 29 2026: Vancouver Elks'
    Tribe feed came back "JSONDecodeError: Expecting ',' delimiter ... char
    33234" -- the rendered text/HTML of a JSON tab is not the JSON (entities
    like &amp; in page.content(), viewer chrome in inner_text). Read the raw
    response body first; the rendered copies are fallbacks."""
    import html as _html
    tries = []
    if resp is not None:
        try:
            tries.append(resp.text())
        except Exception:
            pass
    try:
        tries.append(page.inner_text("body"))
    except Exception:
        pass
    try:
        raw = page.content()
        start, end = raw.find("{"), raw.rfind("}")
        if start == -1 or end == -1:
            start, end = raw.find("["), raw.rfind("]")
        if start != -1 and end != -1:
            tries.append(_html.unescape(raw[start:end + 1]))
    except Exception:
        pass
    err = None
    for t in tries:
        try:
            return json.loads(t)
        except Exception as e:
            err = e
    raise err or json.JSONDecodeError("no JSON on page", "", 0)


def fetch_headless_capture(url, match, wait_s=25, settle_s=6, max_bodies=20, click=None, click_times=1, scrolls=0):
    """Render `url` and return the bodies of every response whose URL contains
    `match` (a substring or a tuple of substrings), across all frames -- the
    way to read an embedded app (Wix Events, Sep 21 2026) that fetches its
    data from its own API after the page loads. Returns a list of
    (response_url, status, body_text). click: a selector to press once after
    the page settles (a date picker that only loads when opened); a missing or
    stubborn button is ignored."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise HeadlessUnavailable("playwright not installed") from e
    needles = (match,) if isinstance(match, str) else tuple(match)
    got = []

    def on_response(resp):
        try:
            u = resp.url
            if any(n in u for n in needles) and len(got) < max_bodies:
                ct = (resp.headers.get("content-type") or "").lower()
                if "json" in ct or "javascript" in ct or "text" in ct or not ct:
                    got.append((u, resp.status, resp.text()))
        except Exception:
            pass

    with sync_playwright() as p:
        browser = _launch(p)
        try:
            ctx = _new_context(browser)
            page = ctx.new_page()
            page.on("response", on_response)
            page.goto(url, wait_until="domcontentloaded", timeout=45_000)
            _wait_out_challenge(page, wait_s)
            # Scroll once so lazy widgets below the fold load too.
            try:
                page.mouse.wheel(0, 1600)
            except Exception:
                pass
            time.sleep(settle_s)
            # scrolls (Dec 31 2026): a list that loads its next page each time the bottom is reached.
            for _n in range(scrolls):
                try:
                    page.evaluate("window.scrollTo(0, 0)")
                    time.sleep(0.4)
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    time.sleep(2.5)
                except Exception:
                    break
            # click_times (Dec 28 2026): a "Show more" list that grows a page
            # per press (Eventbrite organizer pages) is pressed until it stops.
            for _n in range(max(1, int(click_times)) if click else 0):
                try:
                    page.click(click, timeout=8_000)
                    time.sleep(settle_s)
                except Exception as e:
                    if _n == 0:
                        print(f"  note: headless click on {click}: {type(e).__name__}")
                    break
            return got
        finally:
            browser.close()
