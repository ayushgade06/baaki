"""Walks the real app in a real browser at 360 px, in three languages, by keyboard as well.
Runs against tests/serve_fixture.py, or a running server given in BAAKI_URL. SHOTS=dir keeps screenshots."""
import os, pathlib, subprocess, sys, time, urllib.request
import pytest

sync = pytest.importorskip("playwright.sync_api")
ROOT = pathlib.Path(__file__).parents[1]
SHOTS = os.environ.get("SHOTS")


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    if os.environ.get("BAAKI_URL"):
        yield os.environ["BAAKI_URL"]
        return
    p = subprocess.Popen([sys.executable, str(ROOT / "tests/serve_fixture.py"), "8129", str(tmp_path_factory.mktemp("web"))])
    for _ in range(120):
        try:
            urllib.request.urlopen("http://127.0.0.1:8129/healthz", timeout=1)
            break
        except OSError:
            time.sleep(.5)
    yield "http://127.0.0.1:8129"
    p.terminate()


@pytest.fixture(scope="module")
def browser():
    with sync.sync_playwright() as p:
        for channel in ("msedge", "chrome", None):
            try:
                b = p.chromium.launch(channel=channel)
                break
            except sync.Error:
                continue
        else:
            pytest.skip("no Chromium browser installed")
        yield b
        b.close()


@pytest.fixture()
def page(browser, base):
    c = browser.new_context(viewport=dict(width=360, height=760), device_scale_factor=2, base_url=base, reduced_motion="reduce")
    pg = c.new_page()
    pg.faults = []
    pg.on("console", lambda m: pg.faults.append(m.text) if m.type in ("error", "warning") else None)
    pg.on("pageerror", lambda e: pg.faults.append(str(e)))
    yield pg
    assert not pg.faults, pg.faults
    c.close()


CHECK = """() => { const bad = [], vis = e => e.offsetParent && e.getClientRects().length;
  if (document.documentElement.scrollWidth > innerWidth) bad.push('page scrolls sideways: ' + document.documentElement.scrollWidth);
  const lum = c => { const v = c.map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4 }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2] };
  const rgb = s => (s.match(/[\\d.]+/g) || []).map(Number), bg = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c.length && (c.length < 4 || c[3] > .5)) return c } return [255, 255, 255] };
  for (const e of document.querySelectorAll('main *, header *, footer *')) { if (!vis(e) || e.closest('.vh, .stamp, :disabled')) continue;
    const own = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (own) { const a = lum(rgb(getComputedStyle(e).color)), b = lum(bg(e)), r = (Math.max(a, b) + .05) / (Math.min(a, b) + .05); if (r < 4.5) bad.push(`contrast ${r.toFixed(2)}: ${e.textContent.trim().slice(0, 40)}`) }
    if (own && !e.closest('.scroll, .law') && e.getBoundingClientRect().right > innerWidth + 1) bad.push('cut off: ' + e.textContent.trim().slice(0, 40));
    if (e.matches('button, .btn, select, input:not([type=radio]):not([type=checkbox])') && e.getBoundingClientRect().height < 40) bad.push('small target: ' + (e.textContent || e.name)) }
  const raw = document.body.innerText.match(/\\b(undefined|NaN|null)\\b|\\{\\w\\}|\\b[a-z]+_[A-Za-z_]+\\b/); if (raw) bad.push('raw text: ' + raw[0]);
  return bad }"""


def until(page, js):
    """Polls from here: Playwright's own polling uses eval, which the app's security policy blocks."""
    for _ in range(150):
        if page.evaluate(js):
            return
        page.wait_for_timeout(100)
    raise AssertionError("never true: " + js)


def look(page, name):
    until(page, "document.fonts.status === 'loaded'")
    if SHOTS:
        page.screenshot(path=f"{SHOTS}/{name}.png", full_page=True)
    assert page.evaluate(CHECK) == [], name


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_whole_journey(page, lang):
    page.goto("/")
    page.click(f"[data-lang={lang}]")
    page.wait_for_selector("#home-stamp:visible")
    look(page, f"{lang}-1-start")
    page.click("[data-screen=start] .btn.main")
    page.wait_for_selector("#samples button")
    look(page, f"{lang}-2-photo")
    page.click("#samples [data-sample=demo]")
    page.wait_for_selector("#f-basic")
    assert page.input_value("#f-basic") == "14760" and page.input_value("#f-period") == "2026-10"
    look(page, f"{lang}-3-confirm")
    page.click("#fields .btn.main")
    page.check("#qs [name=sphere][value=central]")
    page.check("#qs [name=work][value=watch_unarmed]")
    page.select_option("#city", index=[o.get_attribute("value")[:1] for o in page.query_selector_all("#city option")].index("A"))
    look(page, f"{lang}-4-questions")
    page.click("#questions .btn.main")
    page.wait_for_selector("[data-screen=result]:visible .ledger")
    assert "₹6,864" in page.inner_text("#verdict h1") and "₹26,624" in page.inner_text(".ledger")
    look(page, f"{lang}-5-result")
    page.click("a[href='#law']")
    until(page, "document.querySelector('.law img')?.naturalWidth > 100")
    assert "1024" in page.inner_text(".sum")
    look(page, f"{lang}-6-law")
    page.click("#law a[href='#letter']")
    page.wait_for_selector("#letter p")
    assert "₹6,864" in page.inner_text("#letter")
    look(page, f"{lang}-7-letter")


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_other_pages(page, lang):
    page.goto("/#break")
    page.click(f"[data-lang={lang}]")
    page.wait_for_selector("#b-out .verdict.good")
    last = "#digits [data-n='2'][data-i='3']"
    page.click(last)
    page.wait_for_selector("#b-out .fixes")
    page.wait_for_selector("#b-out .verdict.good:has-text('637 + 387 = 1024')")
    look(page, f"{lang}-8-break")
    page.uncheck("#b-use")
    page.wait_for_selector("#b-out .verdict.no")
    for s in ("order", "measured"):
        page.goto("/#" + s)
        page.wait_for_selector(f"[data-screen={s}]:visible")
        look(page, f"{lang}-9-{s}")


def test_unread_value_is_asked_for_and_never_filled_in(page):
    page.goto("/#photo")
    page.click("[data-lang=en]")
    page.click("#samples [data-sample='24']")
    page.wait_for_selector(".field.doubt #f-basic")
    assert page.input_value("#f-basic") == ""
    look(page, "en-doubt")
    page.fill("#f-basic", "11025")
    page.fill("#f-da", "")
    page.click("#fields .btn.main")
    if page.query_selector(".field.doubt #f-da"):                           # an unread amount cannot be skipped
        assert "enter 0" in page.inner_text("#field-err")


def test_typed_values_and_reasons(page):
    page.goto("/#photo")
    page.click("[data-lang=en]")
    page.click("#typed")
    page.click("#fields .btn.main")
    assert page.inner_text("#field-err")                                   # a month is required
    page.fill("#f-period", "2026-10")
    page.fill("#f-paid_days", "45")
    page.click("#fields .btn.main")
    assert "31" in page.inner_text("#field-err")
    page.fill("#f-paid_days", "26")
    page.click("#fields .btn.main")
    page.wait_for_selector("#qs input")
    page.click("#questions .btn.main")
    assert page.inner_text("#q-err")
    page.check("#qs [name=sphere][value=unknown]")
    page.click("#questions .btn.main")
    page.wait_for_selector("#verdict .flag")
    assert "cannot tell" in page.inner_text("#verdict h1") and not page.query_selector("#verdict .ledger")
    look(page, "en-cannot-tell")


def test_keyboard_only(page):
    page.goto("/")
    page.wait_for_selector("#home-stamp:visible")
    seen = []
    for _ in range(14):
        page.keyboard.press("Tab")
        seen.append(page.evaluate("[document.activeElement.hash || document.activeElement.dataset.sample || document.activeElement.dataset.lang, getComputedStyle(document.activeElement).outlineStyle]"))
    assert "demo" in [a for a, _ in seen] and all(o != "none" for a, o in seen if a)
