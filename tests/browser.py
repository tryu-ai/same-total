"""Check the offline app in a clean Chrome context with invented rows only."""

from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = sys.argv[1] if len(sys.argv) > 1 else (ROOT / "index.html").as_uri()
assert URL.startswith(("file:", "https://", "http://127.0.0.1"))
A = (ROOT / "example-a.csv").read_bytes()
B = (ROOT / "example-b.csv").read_bytes()


def run(b, w, lang):
    ctx = b.new_context(viewport={"width": w, "height": 844}, accept_downloads=True)
    p = ctx.new_page()
    p.set_default_timeout(4500)
    issues = []
    seen = []
    p.on(
        "console", lambda c: issues.append(c.text[:150]) if c.type == "error" else None
    )
    p.on("pageerror", lambda e: issues.append(str(e)[:150]))
    p.on("request", lambda r: seen.append(r.url.split("#")[0]))
    loc = p.locator

    def box():
        assert p.evaluate("document.documentElement.scrollWidth<=window.innerWidth"), (
            w,
            p.url,
        )
        assert p.evaluate(
            "Array.from(document.querySelectorAll('.line,.slip,.total,.choices button,.stat')).every(x=>x.scrollWidth<=x.clientWidth+1)"
        ), p.url

    def feed(v1, v2):
        for col, buf in zip("AB", [v1, v2]):
            loc("#input" + col).set_input_files(
                dict(name="example.csv", mimeType="text/csv", buffer=buf)
            )
        assert not loc("#result").inner_text()
        loc("#go").click()
        loc("#go:enabled").wait_for()
        box()

    def grab(button):
        with p.expect_download() as e:
            loc(button).click()
        return e.value.path().read_bytes()

    def switch(part):
        loc('#nav a[href="#' + part + lang + '"]').click()
        loc({"study-": "#counts", "check-": "#go", "": "#playbottom"}[part]).wait_for()
        box()

    p.goto(URL + "#" + lang)
    loc("#playbottom").wait_for()
    box()
    assert "92.50" in p.inner_text(".slip .total")
    for i in range(4):
        loc(f'[data-choice="{i}"]').click()
        assert loc(".explain .teal").count() == 1
        if i == 3:
            assert "4 / 4" in loc(".explain").inner_text()
        box()
        loc("#next").click()
    loc('[data-choice="1"]').click()
    assert loc(".explain .rust").count() == 1
    switch("check-")
    assert "4 / 6" in loc(".stats").inner_text()
    assert grab("#aFile") == A and grab("#bFile") == B
    assert len(grab("#rows").splitlines()) == 15
    loc('button[data-tab="all"]').click()
    assert loc("tbody tr").count() == 6
    loc("#clear").click()
    assert not loc("#result").inner_text()
    feed(A, A)
    assert loc("#rows").is_disabled() and "0 / 6" in loc(".stats").inner_text()
    feed(A, B)
    assert loc("tbody tr").count() == 6
    loc('button[data-tab="review"]').click()
    assert loc("tbody tr").count() == 7
    assert b"T11" not in grab("#rows")
    for bad in [
        A + b"x,y,z,\xff",
        A.replace(b"T1", b"<img>"),
        A.replace(b"72.50", b"=1"),
    ]:
        feed(A, bad)
        assert loc("#status").inner_text() and not loc("#result").inner_text()
    large = (
        A.splitlines()[0]
        + b"\n"
        + b"".join(f"A,T{i},USD,1\n".encode() for i in range(40))
    )
    feed(large, large.replace(b",1\n", b",2\n"))
    assert loc("tbody tr").count() == 12
    loc("#more").click()
    assert "T12" in loc("tbody").inner_text()
    loc("#prev").click()
    assert "T12" not in loc("tbody").inner_text()
    switch("study-")
    assert "281,701" in loc(".stats").inner_text()
    assert grab("#counts") == (ROOT / "counts.csv").read_bytes()
    for mode in ["ledger", "bank"]:
        loc(f'[data-kind="{mode}"]').click()
        for tier in ["small-pilot", "small", "medium", "large"]:
            loc(f'[data-tier="{tier}"]').click()
            assert loc("tbody tr").count() == (6 if mode == "ledger" else 4)
            if tier == "large" and mode == "bank":
                assert "99.999972%" in loc(".focus").inner_text()
            box()
    switch("check-")
    assert loc("#inputA").input_value() == "" and "4 / 6" in loc(".stats").inner_text()
    loc("#opts .lang").click()
    loc("html[lang^=" + ("en" if lang == "zh" else "zh") + "]").wait_for()
    box()
    assert not issues, issues
    assert seen == [URL], seen
    if URL.startswith("https://"):
        assert p.evaluate("!localStorage.length && !sessionStorage.length")
    print("OK", w, lang, "no additional requests")
    ctx.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    for width in [1280, 810, 390, 320]:
        for language in ["zh", "en"]:
            run(browser, width, language)
    browser.close()
