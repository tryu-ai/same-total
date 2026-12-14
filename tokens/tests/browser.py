"""Exercise two self-contained files with Chromium and the network offline."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright, expect

HOME = Path(__file__).resolve().parents[1]


def test(page, locale, width, dest):
    zh = locale == "zh"
    page.set_viewport_size({"width": width, "height": 900})
    link = HOME / ("zh/index.html" if zh else "index.html")
    page.goto(link.as_uri())
    q = page.locator

    def get(k):
        return q("#" + k).text_content()

    def fit():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

    assert get("dear") == "+12.78%" and get("cheap") == "−5.46%"
    assert "28,109,060,951" in get("question")
    assert get("actual") == "−2.18%" and get("approx") == "−30.48%"
    q("#hitPct").focus()
    page.keyboard.press("Home")
    assert get("dear") == "+22.27%" and get("cheap") == get("dear")
    page.keyboard.press("End")
    assert get("cheap") == get("dear")
    q("#resetHits").click()
    q('[data-pay="100"]').click()
    assert get("approx") == "−13.09%" and get("actual") == "+22.27%"
    assert q("#weekRows tr.reversed").count() == 9
    assert "9" in get("weekText")
    q('[data-pay="80"]').click()
    assert q("#weekRows tr.reversed").count() == 0
    assert get("costOld") == "¥0.4536024" and get("rateDelta") == "+8.64%"
    fit()
    q("#billed").fill("0.6")
    assert get("costOld") == "¥0.6000000" and get("rateDelta").startswith("−")
    q("#billed").fill("0")
    assert get("rateDelta") == ("百分比无定义" if zh else "No percentage")
    q("#billed").fill("-1")
    assert not q("#calculated").is_visible() and q("#receipt").is_disabled()
    q("[data-example=b]").click()
    assert q("#billed").input_value() == ""
    assert get("costOld") == "¥0.6516024" and get("rateDelta").startswith("−")
    q("[data-example=edge]").click()
    with page.expect_download() as dl:
        q("#reduce").click()
    save = dest / (locale + str(width) + ".csv")
    dl.value.save_as(save)
    assert save.read_bytes() == (HOME / "examples/summary.csv").read_bytes()
    q("#blank").click()
    assert not q("#calculated").is_visible()
    for path in ["boundary.csv", "summary.csv"]:
        q("#file").set_input_files(HOME / "examples" / path)
        expect(q("#calculated")).to_be_visible()
        assert (
            q("#block").input_value().strip()
            == (HOME / "examples/summary.csv").read_text().strip()
        )
    assert not q("#pairNote").is_visible()
    q("[data-method=cache]").click()
    q("#hits").fill("11900")
    assert "…" in get("rateDelta")
    q("#longHits").fill("11901")
    assert q("#err").is_visible() and q("#receipt").is_disabled()
    assert not q("#calculated").is_visible()
    q("#longHits").fill("6666")
    assert q("#calculated").is_visible() and "…" not in get("rateDelta")
    expected = (
        512001 * 20
        + 256001 * 60
        + 1000 * (3 * 80 + 240)
        - (11900 - 6666) * 16
        - 6666 * 48
    ) / 1e7
    assert abs(float(get("costNew").removeprefix("¥")) - expected) < 0.00006
    assert q("#receipt").is_enabled()
    q("#block").fill("prompt_tokens,completion_tokens\nhello,=office()")
    assert q("#reduce").is_disabled() and not q("#calculated").is_visible()
    q("#compute").click()
    assert q("#err").is_visible() and "hello" not in get("err")
    assert "2" in get("err")
    q("#file").set_input_files(
        {
            "name": "demo.csv",
            "mimeType": "text/csv",
            "buffer": b"password,words\nEXAMPLE_42_TOKEN,4\n",
        }
    )
    expect(q("#err")).to_contain_text("表头" if zh else "header")
    assert q("#block").input_value() == "" and "EXAMPLE_42_TOKEN" not in page.content()
    q("#block").fill("prompt_tokens,completion_tokens\n128000,0\n64000,20")
    q("#compute").click()
    expect(q("#calculated")).to_be_visible()
    assert q("#hits").input_value() == "0" and q("#longHits").input_value() == ""
    if q("[data-method=price]").get_attribute("aria-pressed") == "false":
        q("[data-method=price]").click()
    assert ("同一档" if zh else "one band") in get("why")
    q("#block").fill(
        "band,calls,prompt_tokens,completion_tokens\n1-128000,0,0,0\n128001-256000,0,0,0\n256001-1000000,1000000000,1000000000000000,1000000000000000"
    )
    q("#compute").click()
    assert get("costOld") == "¥52,800,000,000.00"
    fit()
    q("#shared").fill("99")
    assert q("#pilotError").is_visible() and not q("#pOut").is_visible()
    q("#shared").fill("0")
    q("#won").fill("0")
    assert get("unitNew") == ("无合格件" if zh else "No passes")
    q("#pilotReset").click()
    assert "1.20" in get("labor") and get("unitOld") == "¥3.3333"
    q("#wage").fill("0")
    assert "1.20" not in get("labor")
    q("#pilotReset").click()
    q("[data-example=a]").click()
    page.evaluate(
        """()=>{window.pressed=[];window.print=()=>window.pressed.push(document.body.dataset.print)}"""
    )
    for k in ["receipt", "pilotPrint"]:
        q("#" + k).click()
    assert page.evaluate("window.pressed.join(',')") == "receipt,pilot"
    assert page.evaluate("document.body.dataset.print===undefined")
    assert not page.evaluate(
        "Object.keys(localStorage).length||Object.keys(sessionStorage).length"
    )
    page.evaluate("document.querySelectorAll('details').forEach(x=>x.open=true)")
    fit()
    print(locale, width, "passed", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", default=None)
    args = parser.parse_args()
    with sync_playwright() as p, TemporaryDirectory() as tmp:
        br = p.chromium.launch(channel=args.channel)
        context = br.new_context(offline=True, accept_downloads=True)
        page = context.new_page()
        errors = []
        external = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on(
            "request",
            lambda req: (
                external.append(req.url)
                if req.url.startswith(("http://", "https://"))
                else None
            ),
        )
        for loc in ["en", "zh"]:
            for width in [1280, 810, 500, 390, 320]:
                test(page, loc, width, Path(tmp))
        assert not external and not errors, (external, errors)
        offline = br.new_page(java_script_enabled=False, offline=True)
        for path in ["index.html", "zh/index.html"]:
            offline.goto((HOME / path).as_uri())
            assert offline.locator("#weekRows tr").count() == 16
            assert offline.locator("#dear").text_content() == "+12.78%"
        br.close()
        print(
            "No external requests or script errors. The static results also render without JS."
        )


if __name__ == "__main__":
    main()
