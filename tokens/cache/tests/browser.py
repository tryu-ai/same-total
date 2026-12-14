"""Offline UI and privacy regression. Requires Playwright and Chromium."""

from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import sys

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import review  # noqa: E402


def get(pg, key):
    with TemporaryDirectory() as td:
        with pg.expect_download() as d:
            pg.locator(key).click()
        path = Path(td) / "review"
        d.value.save_as(path)
        return path.read_text()


def fits(pg):
    for w, h in [
        (1440, 960),
        (1024, 740),
        (800, 800),
        (731, 800),
        (390, 844),
        (320, 670),
    ]:
        pg.set_viewport_size(dict(width=w, height=h))
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), w


def upload(pg, left, right=None):
    for node, data in [("#onFile", left), ("#offFile", right)]:
        if data is not None:
            pg.locator(node).set_input_files(
                {
                    "name": "name-never-export.csv",
                    "buffer": data,
                    "mimeType": "text/csv",
                }
            )
            assert pg.locator("#download").is_disabled()
    pg.click("#load")
    expect(pg.locator("#onFile")).to_have_value("")
    expect(pg.locator("#offFile")).to_have_value("")


def run(pg, loc):
    errors = []
    req = []
    pg.set_default_timeout(4500)
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.on("request", lambda r: req.append(r.url))
    pg.goto(loc.as_uri())
    pg.evaluate("document.querySelector('details').open=true")
    assert pg.inner_text("#onBill") == "$1,245.184"
    assert pg.inner_text("#offBill") == "$1,310.72"
    pg.click("#warm")
    assert pg.inner_text("#offBill") == "$999.424"
    pg.click("[data-stay='1724']")
    assert "$0.024" in pg.inner_text("#result")
    pg.locator("#survive").press("ArrowRight")
    assert "$0.014" in pg.inner_text("#result")
    assert pg.inner_text("#change") == "+25.02%"
    fits(pg)
    for item, delta in [("short", "+34.64%"), ("long", "+16.46%"), ("high", "+25.23%")]:
        pg.select_option("#assumption", item)
        assert pg.inner_text("#change") == delta
    for key, pct in [
        ("traceA", "+4.43%"),
        ("traceB", "−3.64%"),
        ("thinking", "−8.88%"),
        ("coder", "−6.91%"),
    ]:
        pg.click(f"[data-dataset={key}]")
        assert pg.inner_text("#change") == pct, (key, pg.inner_text("#change"))
        if key == "traceA":
            assert "2,600" in pg.inner_text("#units") and "1,404" in pg.inner_text(
                "#units"
            )
    pg.click("#flip")
    assert pg.inner_text("#change") == "+3.99%"
    pg.click("#flip")
    assert pg.inner_text("#change") == "−6.91%"
    assert get(pg, "[data-file=twins]") == (ROOT / "examples/twins.csv").read_text()
    for kind, direction in [
        ("unknown", "depends"),
        ("warm", "off"),
        ("cold", "on"),
        ("other", "depends"),
        ("more", "off"),
    ]:
        pg.click(f"[data-try={kind}]")
        item = json.loads(get(pg, "#download"))
        assert item["direction"] == direction
    pg.click("[data-try=cold]")
    for bad, target in [
        ("24577", "#write"),
        ("0", "#total"),
        ("2.4", "#hit"),
        ("-1", "#off"),
        ("30000", "#cap"),
    ]:
        pg.click("[data-try=cold]")
        pg.fill(target, bad)
        assert pg.locator("#error").is_visible()
        assert (
            pg.locator("#download").is_disabled() and pg.locator("#print").is_disabled()
        )
        assert pg.text_content("#span") == ""
    pg.click("#reset")
    pg.fill("#total", "4095")
    pg.fill("#hit", "0")
    assert json.loads(get(pg, "#download"))["direction"] == "equal"
    pg.fill("#total", "4096")
    pg.fill("#hit", "4095")
    pg.fill("#off", "4096")
    pg.fill("#write", "0")
    pg.select_option("#price", "1.5")
    assert pg.inner_text("#span") == "+$0.000001425"
    pg.fill("#total", "400000000000")
    pg.fill("#hit", "0")
    pg.fill("#write", "400000000000")
    fits(pg)
    pg.click("#reset")
    left = ROOT / "examples/twins.csv"
    right = ROOT / "examples/cold-off.csv"
    upload(pg, left.read_bytes(), right.read_bytes())
    pg.fill("#write", "24576")
    data = get(pg, "#download")
    assert "name-never" not in data
    out = json.loads(data)
    expected = review.project(
        review.summarize(review.records(left), review.records(right)), 24576
    )
    for key, v in expected.items():
        assert out[key] == v, (key, out[key], v)
    assert out["origin"] == "file" and out["direction"] == "on"
    pg.evaluate("window.print=()=>window.dispatchEvent(new Event('beforeprint'))")
    pg.click("#print")
    assert "name-never" not in pg.text_content("#paper")
    assert "$0.1245184" in pg.text_content("#paper")
    for bad in [
        b"wrong",
        b"input,cached\n1,0",
        b"input,cached\n16384,0\n10000,0",
        b"x" * 4000001,
        b"\xff\xfe\xfd",
    ]:
        upload(pg, left.read_bytes(), bad)
        expect(pg.locator("#error")).to_be_visible()
        assert (
            pg.locator("#print").is_disabled() and pg.locator("#download").is_disabled()
        )
        assert pg.text_content("#paper") == "" and pg.text_content("#span") == ""
    huge = b"input,cached\n" + b"2000000,2000000\n" * 200000
    upload(pg, huge)
    assert pg.input_value("#total") == pg.input_value("#hit") == "400000000000"
    upload(pg, huge, huge)
    result = json.loads(get(pg, "#download"))
    assert result["direction"] == "equal" and result["write_cap"] == 0
    pg.click("#reset")
    assert not pg.input_value("#total") and pg.locator("#print").is_disabled()
    pg.evaluate('location.hash="#pool"')
    expect(pg.locator("#change")).to_have_text("+3.99%")
    assert not errors and req == [loc.as_uri()], (errors, req)
    print(
        loc.relative_to(ROOT), "passed offline at six widths with 200,000 paired rows"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel")
    args = parser.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch(channel=args.channel)
        for name in ["index.html", "zh/index.html"]:
            page = b.new_page(offline=True)
            run(page, ROOT / name)
            page.close()
        b.close()
