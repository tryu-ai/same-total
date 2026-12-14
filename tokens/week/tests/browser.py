"""Offline, end to end. Run after build.py. Requires Playwright and Chromium."""

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlparse, unquote

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parents[1]
STUDY = json.loads((HERE.parent / "study/weeks.json").read_text())["base"]
VIEWS = [(320, 680), (390, 844), (768, 1024), (1001, 780), (1440, 915)]


def change(u, v, key):
    a, b = u["e7"] * v.get(key, 1), v["e7"] * u.get(key, 1)
    p = (Decimal((b - a) * 100) / a).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return f"{p:+,.2f}%".replace("-", "−")


def check(page, path, tmp):
    page.goto(path.as_uri())
    page.set_default_timeout(4000)
    L = page.locator

    def read(id):
        return L("#" + id).inner_text()

    def valid():
        assert L("#results").is_visible()
        assert L("#save").is_enabled() and L("#print").is_enabled()
        assert "FreeInference" in L("#sheet").text_content()

    def invalid():
        assert L("#results").is_hidden() and L("#save").is_disabled()
        assert L("#print").is_disabled() and not L("#sheet").text_content()

    def widths():
        for w, h in VIEWS:
            page.set_viewport_size({"width": w, "height": h})
            sw = page.evaluate("document.documentElement.scrollWidth")
            assert sw <= w, (w, sw)

    def load(data):
        L("#upload").set_input_files(
            dict(name="private-name.csv", mimeType="text/csv", buffer=data)
        )

    assert L("#choices button").count() == 15
    for link in L("a[href]").evaluate_all("nodes=>nodes.map(n=>n.href)"):
        u = urlparse(link)
        if u.scheme == "file":
            local = Path(unquote(u.path))
            assert local.is_file(), local.name
            if u.fragment and local == path:
                assert L("#" + u.fragment).count() == 1
    valid()
    widths()
    assert read("userChange") == "−48.17%" and read("callChange") == "+1.42%"
    assert read("active") == "−40.00%" and read("common") == "+12.64%"
    assert read("flips").startswith("5 / 15")
    for min_, n in [(1, 3), (5, 1), (0, 5)]:
        L(f"[data-min='{min_}']").click()
        assert read("flips").startswith(f"{n} / 15")
        assert L("#choices .hit").count() == n
    for plan, run in STUDY.items():
        L(f"[data-plan='{plan}']").click()
        assert L("#choices .hit").count() == run["counts"]["calls_active"]["opposite"]
        for j, pair in enumerate(run["intervals"]):
            L("#choices button").nth(j).click()
            a, b = run["weekly"][j : j + 2]
            assert read("callChange") == change(a, b, "calls")
            assert read("userChange") == change(a, b, "active")
            L("#loadWeeks").click()
            valid()
            assert read("rate") == read("callChange") and read("active") == read(
                "userChange"
            )
            assert read("total") == change(a, b, "")
            assert L("#paired").is_checked() == bool(pair["common"])
            if pair["common"]:
                h = pair["common"]
                assert change(h["earlier"], h["later"], "active") == read("common")
                assert read("common") in read("subset")
            else:
                assert read("common") == "–" and "10" in read("subset")
    assert "−30.43%" in read("cohortResult")
    L("[data-cohort='matched']").click()
    assert "+6.14%" in read("cohortResult") and read("frequency") == "+16.14%"
    assert read("perCall") == "−8.61%"
    L("[data-example=credits]").click()
    L("#instructions summary").click()
    L("#explain summary").click()
    widths()
    assert read("common") == "+50.00%" and read("active") == "+12.50%"
    L("#limit").fill("0")
    assert "0" in read("space")
    L("#future").fill("0")
    assert L("#print").is_disabled() and not L("#sheet").text_content()
    assert L("#budgetError").is_visible() and L("#save").is_enabled()
    L("#future").fill("1")
    L("#limit").fill("100")
    valid()
    assert "7 " in read("space")
    L("#n1").fill("31")
    invalid()
    assert L("#inputError").is_visible()
    L("[data-mode=money]").click()
    invalid()
    assert L("#inputError").is_hidden() and L("#commonRows").is_hidden()
    for key in ["money", "credits"]:
        csv = (HERE / ("examples/" + key + ".csv")).read_bytes()
        load(csv)
        expect(L("#results")).to_be_visible()
        valid()
        assert "private-name" not in L("body").text_content()
        with page.expect_download() as result:
            L("#save").click()
        dest = tmp / "sample.csv"
        result.value.save_as(dest)
        assert dest.read_bytes() == csv
        dest.unlink()
        L("#paired").uncheck()
        assert read("common") == "–"
        with page.expect_download() as result:
            L("#save").click()
        result.value.save_as(dest)
        assert dest.read_bytes().splitlines() == csv.splitlines()[:3]
        L("#paired").check()
        valid()
    for b in [
        b"name,amount,person\nblocked,4,3",
        b"\\n" * 2200,
        b"\xff",
        csv.replace(b"credits", b"=SUM(1)", 1),
    ]:
        L("[data-example=june]").click()
        valid()
        load(b)
        expect(L("#inputError")).to_be_visible()
        invalid()
        assert not L("#a0").input_value()
    L("#empty").click()
    invalid()
    for k, num in zip(
        ("a0", "n0", "m0", "a1", "n1", "m1"),
        ("1", "3", "0", "2", "8", "0"),
        strict=True,
    ):
        L("#" + k).fill(num)
    valid()
    assert read("rate") in ("Both zero", "均为零")
    L("#m1").fill("0.000000000001")
    valid()
    assert read("rate") in ("No base", "基数为零")
    L("#m1").fill("1000000000000")
    L("#limit").fill("1000000000000")
    L("#future").fill("1000000000000")
    L("#m0").fill("0.000000000001")
    valid()
    widths()
    L("#paired").check()
    invalid()
    for j in (2, 3):
        for k in ("a", "n", "m"):
            L(f"#{k}{j}").fill("0")
    valid()
    assert read("common") == "–" and read("commonMeta") in ("No overlap", "无交集")
    L("#m2").fill("1")
    invalid()
    L("#empty").click()
    for e in L("input[type=text]").all():
        assert e.input_value() == ""
    assert page.evaluate(
        "document.querySelectorAll('[id]').length === new Set([...document.querySelectorAll('[id]')].map(v=>v.id)).size"
    )


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--channel")
    errors = []
    args = arg.parse_args()
    with TemporaryDirectory() as tmp, sync_playwright() as play:
        br = play.chromium.launch(channel=args.channel)
        for loc in ["zh/index.html", "index.html"]:
            p = br.new_page(offline=True, accept_downloads=True)
            p.on("pageerror", lambda exc: errors.append(str(exc)))
            p.on(
                "request",
                lambda r: (
                    errors.append("network request")
                    if r.url.startswith(("http:", "https:"))
                    else None
                ),
            )
            p.on(
                "console",
                lambda m: errors.append(m.text) if m.type == "error" else None,
            )
            check(p, HERE / loc, Path(tmp))
            assert not errors, errors
            p.close()
            print(loc, "passed offline at five widths, two tariffs and 15 pairs.")
        br.close()


if __name__ == "__main__":
    main()
