"""Exercise the public UI with local files and no network. Playwright is optional."""
from pathlib import Path
import argparse
import csv
import io
import json
from playwright.sync_api import sync_playwright, expect

BASE = Path(__file__).resolve().parents[1]
SITE = "https://tryu-ai.github.io/same-total/tokens/assign/"


def check(b, locale, width, live):
    page = b.new_page(viewport={"width": width, "height": 888}, java_script_enabled=True,
                      accept_downloads=True, offline=not live, reduced_motion="reduce")
    page.set_default_timeout(6000)
    req, errors = [], []
    page.on("pageerror", lambda e: errors.append(str(e)[:120]))
    page.on("console", lambda m: errors.append(m.text[:120]) if m.type == "error" else None)
    page.on("request", lambda r: req.append((r.url, r.resource_type, r.method)))
    path = (BASE / locale / "index.html").as_uri()
    url = SITE + locale if live else path
    page.goto(url, wait_until="load", timeout=25000)
    q = page.locator
    expect(q("#report")).to_be_visible()
    assert "1,129,996" in q("#weeks").inner_text()
    assert q("#da").inner_text() == "$3.00"
    q("[data-x='120']").click()
    assert [q(i).inner_text() for i in ("#da", "#db")] == ["$30.60", "$16.90"]
    q("#shift").focus()
    q("#shift").press("End")
    assert q("#da").inner_text() == "$37.50"
    q("#shift").press("Home")
    assert q("#db").inner_text() == "$44.50"
    for j, point in enumerate(["5.82%", "5.15%", "1.01%", "0.25%", "0%"]):
        q("#plan").select_option(str(j))
        assert q("#columns b").first.inner_text() == point
        assert q("#weekly tr").count() == 16
    q(".history summary").click()
    q("#schema summary").click()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    q("#amounts button").last.click()
    assert "B" in q("#advice strong").inner_text()
    assert "10.00" in q(".proof h4").first.inner_text()
    q("#amounts button").first.click()
    before = q("#teams").input_value()
    for entry in ("", "-1", "15000001", "1e2", "9" * 19, "0.1"):
        q("#one").fill(entry)
        q("#add").click()
        assert q("#teams").input_value() == before and q("#undo").is_hidden()
        assert q("#stepmsg").inner_text()
    q("#one").fill("12000000")
    q("#one").press("Enter")
    assert "12000000" in q("#teams").input_value()
    assert q(".pin").count() == 2
    assert all("30.60" in v for v in q(".proof h4").all_text_contents())
    expect(q("#step")).to_be_hidden()
    q("#undo").click()
    assert q("#teams").input_value() == before
    assert "37.50" in q(".proof h4").last.inner_text()
    q("[data-case=gap]").click()
    assert "-1" in q("#status").inner_text()
    expect(q("#report")).to_be_hidden()
    q("[data-case=detail]").click()
    assert "30.60" in q("#amounts").inner_text()
    q("[data-case=mixed]").click()
    assert "54.00" in q("#advice").inner_text()
    expect(q(".proof")).to_have_count(2)
    q("#amounts button").last.click()
    assert "Support" in q("#need").inner_text()
    q("#one").fill("5500000")
    q("#add").click()
    assert q("#step").is_hidden()
    q("#undo").click()
    q("#clear").click()
    assert q("#advice").inner_text() == "" and q("#teams").input_value() == ""
    assert q("#one").input_value() == ""
    btxt = (BASE / "samples/bill.csv").read_text() + "MayTwo,EUR,tiny,5,0.000000000001\n"
    utxt = (BASE / "samples/teams.csv").read_text() + "MayTwo,甲,2\nMayTwo,乙,3\n"
    for key, data in (("bill", btxt), ("teams", utxt)):
        with page.expect_file_chooser() as pick:
            q(f"[data-file={key}]").click()
        pick.value.set_files({"name": "sample.csv", "mimeType": "text/csv", "buffer": data.encode("utf-8-sig")})
        expect(q("#" + key)).to_have_value(data)
    q("#go").click()
    expect(q("#report")).to_be_visible()
    q("#pool").select_option("1")
    assert "EUR" in q("#billlabel").inner_text() and "甲" in q("#amounts").inner_text()
    q("#pool").select_option("0")
    for button in ["totals", "proof"]:
        with page.expect_download() as dl:
            q("#" + button).click()
        item = dl.value
        value = item.path().read_text(encoding="utf-8-sig")
        if button == "proof":
            doc = json.loads(value)
            assert doc["min"]["cost"]["numerator"] == "3" and doc["max"]["cost"]["numerator"] == "75"
            assert doc["counter"]["meter"] == "write"
            assert doc["max"]["allocations"][1]["meter_counts"] == ["50000000", "0"]
        else:
            rows = list(csv.DictReader(io.StringIO(value)))
            assert len(rows) == 4 and rows[-2]["team"] == "甲" and rows[0]["counter"] == "write"
        item.delete()
    q("#one").fill("5000000")
    q("#add").click()
    q("#pool").select_option("1")
    q("#undo").click()
    assert q("#teams").input_value() == utxt
    q("#teams").fill(utxt.replace("May,A", "May,<tag>"))
    assert q("#report").is_hidden()
    q("#go").click()
    assert q("#status.error").count() and "<tag>" not in q("#status").inner_text()
    q("#clear").click()
    assert q("#totals").is_hidden()
    assert all(u == url and kind == "document" and method == "GET" for u, kind, method in req), req
    if live:
        with page.expect_download() as dl:
            q("#offline").click()
        assert dl.value.path().read_bytes() == (BASE / locale / "index.html").read_bytes()
        dl.value.delete()
    else:
        expect(q("#offline")).to_be_hidden()
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as p:
        for engine in [p.chromium, p.firefox, p.webkit]:
            browser = engine.launch(**({"channel": args.channel} if args.channel and engine == p.chromium else {}))
            for locale in ("", "zh/"):
                for width in ([390] if args.quick else [320, 390, 1280]):
                    print(engine.name, locale or "en", width, flush=True)
                    check(browser, locale, width, args.live)
            browser.close()
    print("Browser checks passed")
