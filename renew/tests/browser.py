"""Optional offline UI regression. Run with Playwright, e.g. --channel chrome."""

from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1]


def ui(browser, size, zh):
    page = browser.new_page(viewport=dict(width=size, height=810))
    page.set_default_timeout(5000)
    errors, traffic = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda request: traffic.append(request.url))
    url = (SITE / ("zh/index.html" if zh else "index.html")).as_uri()
    page.goto(url)
    page.wait_for_selector("nav")
    assert len(traffic) == 1 and traffic[0] == url, traffic
    page.context.set_offline(True)

    def text(id):
        return page.inner_text("#" + id)

    def fill(id, s):
        page.fill("#" + id, s)

    def tap(id):
        page.click("#" + id)

    def overflow():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

    def mode(tab):
        page.click('nav a[href="#' + tab + '"]')
        page.wait_for_selector("#p-" + tab)
        assert page.url == url + "#" + tab
        overflow()

    assert "350.00" in text("r-fees") and page.locator("#rows tbody tr").count() == 2
    page.locator("label:has(#post) span").click()
    assert "+35.00" in text("r-fees")
    assert page.locator("#rows tbody tr").count() == 3
    with page.expect_download() as d:
        tap("export")
    data = d.value.path().read_bytes()
    assert data.endswith(b"3,95.00,105.00,-10.00\r\n")
    tap("use")
    page.wait_for_selector("#p-bill")
    assert "26.67%" in text("r-bill")
    assert "−150.00" in text("r-bill")
    page.click('button[data-number="40"]')
    assert "+300.00" in text("r-bill")
    fill("refunds", "12000")
    assert page.locator("#err-bill").is_visible()
    assert "300.00" not in text("r-bill")
    mode("fees")
    for s in ["1,0,0.005", "1,0,=1+1", "4,5,6", "2,1,0\n\n2,1,0", "2,0,0\n<svg>"]:
        fill("orders", s)
        assert page.locator("#err-fees").is_visible()
        assert page.locator("#use").is_disabled()
        assert page.locator("#export").is_disabled()
        assert page.locator("#rows table").count() == 0
    fill("orders", "100,0,9\n20,0,3")
    tap("use")
    page.wait_for_selector("#p-bill")
    assert page.input_value("#gross") == "120.00"
    assert page.input_value("#variable") == "12.00"
    assert all(
        page.input_value("#" + k) == "" for k in ("margin", "fixed", "ops", "share")
    )
    assert page.locator("#err-bill").is_visible()
    for k, v in dict(margin="50", fixed="0", ops="0", share="20").items():
        fill(k, v)
    assert "20.00%" in text("r-bill")
    if size <= 400:
        page.locator("#share").scroll_into_view_if_needed()
        page.evaluate(
            "document.querySelector('#share').scrollIntoView({block:'center'})"
        )
        page.wait_for_selector("#back")
        tap("back")
        page.wait_for_selector("#back", state="hidden")
    mode("split")
    assert "700.00" in text("r-split") and "613.32" in text("r-split")
    tap("quiet")
    assert "700.00" in text("r-split") and "613.32" not in text("r-split")
    fill("tn", "10000")
    assert "700.00" not in text("r-split")
    assert not page.is_checked("#assignment")
    assert ("分配比例异常" if zh else "Unexpected group") in text("r-split")
    for k in ["assignment", "complete", "costs", "stable"]:
        page.check("#" + k)
    assert not page.locator("#r-split strong").count()
    fill("tn", "20000")
    assert "700.00" in text("r-split")
    fill("cs", "-15.03")
    assert page.locator("#r-split strong").count() == 1
    fill("cs", "1.234")
    assert page.locator("#r-split strong").count() == 0
    assert not any(
        page.evaluate("Object.keys(localStorage).filter(x=>x.startsWith('renew'))")
    )
    tap("wipe")
    assert page.evaluate(
        "Array.from(document.querySelectorAll('input[type=text],textarea')).every(e=>e.value==='')"
    )
    mode("fees")
    assert not page.locator("#rows table").count()
    page.click('.reset[data-kind="fees"]')
    assert page.locator("#rows tbody tr").count() == 2
    fill("orders", "1000000000.00,0.00,1000000000")
    fill("rate", "0")
    overflow()
    assert traffic == [url] and not errors, (traffic, errors)
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    args = parser.parse_args()
    with sync_playwright() as pl:
        b = pl.chromium.launch(channel=args.channel)
        for zh in (True, False):
            for width in (320, 390, 812, 1280):
                ui(b, width, zh)
                print("Checked", width, "zh" if zh else "en", flush=True)
        b.close()
