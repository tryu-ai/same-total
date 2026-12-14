"""Offline end-to-end checks. Install Playwright and Chromium first."""

from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import sys

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import prep  # noqa: E402


def read_download(pg, name):
    with TemporaryDirectory() as tmp:
        with pg.expect_download() as d:
            pg.locator("#" + name).click()
        file = Path(tmp) / "check"
        d.value.save_as(file)
        return file.read_text()


def upload(pg, text):
    pg.locator("#file").set_input_files(
        dict(
            name="test-only-do-not-print.csv", mimeType="text/csv", buffer=text.encode()
        )
    )


def width(pg):
    for w, h in [
        (1440, 920),
        (1024, 768),
        (768, 1024),
        (412, 860),
        (390, 844),
        (320, 680),
    ]:
        pg.set_viewport_size(dict(width=w, height=h))
        assert pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), w


def run(pg, page):
    errors = []
    requests = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("request", lambda r: requests.append(r.url))
    pg.on("console", lambda c: errors.append(c.text) if c.type == "error" else None)
    pg.set_default_timeout(4500)
    pg.goto(page.as_uri())
    pg.evaluate("document.querySelectorAll('details').forEach(n=>n.open=true)")
    assert pg.inner_text("#hit0") == pg.inner_text("#hit1") == "1"
    assert pg.inner_text("#unit1") == "$5.5855"
    assert pg.locator("#timeline table tbody tr").count() == 31
    width(pg)
    pg.click("[data-clock=update_ms]")
    assert pg.inner_text("#hit1") == "3"
    assert pg.inner_text("#unit1") == "$1.8618"
    assert pg.locator("#link").get_attribute("href") == "#update-400"
    pg.click("[data-time='420000']")
    assert (pg.inner_text("#hit0"), pg.inner_text("#hit1")) == ("2", "3")
    pg.locator("#seconds").fill("350")
    assert pg.inner_text("#unit1") == "—"
    pg.locator("#seconds").press("End")
    assert pg.inner_text("#hit0") == pg.inner_text("#hit1") == "5"
    sample = (HERE / "examples/attempts.csv").read_text()
    assert read_download(pg, "template") == sample
    pg.click("#demo")
    assert "26.06%" in pg.inner_text("#answer")
    assert "2, 6" in pg.text_content("#lost") and "4" in pg.text_content("#won")
    pg.click("#cases summary")
    width(pg)
    pg.fill("#ms", "0")
    expect(pg.locator("#error")).to_be_visible()
    assert (
        pg.is_disabled("#save")
        and pg.is_disabled("#print")
        and pg.text_content("#lost") == ""
    )
    pg.fill("#ms", "12000")
    assert "4, 5" in pg.text_content("#won")
    expect(pg.locator("#error")).to_be_hidden()
    assert pg.locator("#link").get_attribute("href") == "#demo-12000"
    pg.evaluate('location.hash="#demo-19600"')
    expect(pg.locator("#hit1")).to_have_text("6")
    upload(pg, sample)
    expect(pg.locator("#ms")).to_have_value("24500")
    pg.fill("#ms", "10000")
    assert pg.locator("#link").is_hidden()
    info = json.loads(read_download(pg, "save"))
    for k, v in prep.score(prep.read(HERE / "examples/attempts.ndjson"), 10000).items():
        assert info[k] == v, k
    assert info["source"] == "local" and "test-only" not in str(info)
    pg.evaluate("window.print=()=>{dispatchEvent(new Event('beforeprint'))}")
    pg.click("#print")
    assert "test-only" not in pg.inner_text("#sheet") and "2, 6" not in pg.inner_text(
        "#sheet"
    )
    pg.click("#reset")
    assert pg.text_content("#sheet") == "" and pg.text_content("#lost") == ""
    for bad in [
        "bad",
        sample.replace(",1,5600", ",2,5600"),
        sample + "x\n",
        "2" * 4000001,
    ]:
        upload(pg, bad)
        expect(pg.locator("#error")).to_be_visible()
        expect(pg.locator("#file")).to_have_value("")
        assert "test-only" not in pg.inner_text("#error") and pg.is_disabled("#save")
        pg.click("[data-time='400000']")
        expect(pg.locator("#error")).to_be_hidden()
    big = (
        prep.HEADER
        + "\n"
        + "\n".join(
            f"{side},{i},1,9000,2000000,0,1000,0,1"
            for side in prep.RUNS
            for i in range(1, 50001)
        )
    )
    assert len(big) < 4_000_000
    upload(pg, big)
    expect(pg.locator("#ms")).to_have_value("9000")
    assert pg.inner_text("#unit1") == "$8.0200"
    pg.fill("#ms", "86400000")
    width(pg)
    pg.click("#clear")
    assert pg.inner_text("#hit0") == "1"
    assert not errors, errors
    assert requests == [page.as_uri()], requests
    print(page.relative_to(HERE), "OK, six viewports, zero additional requests")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--channel")
    args = cli.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch(channel=args.channel)
        for name in ("index.html", "zh/index.html"):
            pg = b.new_page(offline=True)
            run(pg, HERE / name)
            pg.close()
        b.close()


if __name__ == "__main__":
    main()
