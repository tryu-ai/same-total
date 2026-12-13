"""Render a social preview from the actual English example, Chrome and Pillow."""

from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
from io import BytesIO

D = Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    p = b.new_page(viewport=dict(width=1280, height=670))
    p.goto((D / "index.html").as_uri() + "#en")
    p.locator(".slips").wait_for()
    p.add_style_tag(
        content=".paths,footer,#nav,#opts{display:none} .puzzle{margin-top:54px} header .frame:after{content:'Offline CSV check   /   100M synthetic transactions';font:500 16px monospace;color:#224aa2}"
    )
    assert (
        p.locator(".puzzle").bounding_box()["y"]
        + p.locator(".puzzle").bounding_box()["height"]
        < 665
    )
    image = Image.open(BytesIO(p.screenshot())).convert("RGB")
    image.info.clear()
    image.save(D / "preview.png", optimize=True)
    b.close()
