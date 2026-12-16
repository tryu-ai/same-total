"""Use a browser to capture the same receipt and opening text for link previews."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CARD = """
.mast {height:62px}
nav,.links,.jump {display:none}
.grid {width:90%;gap:5%;padding-block:23px 50px;grid-template-columns:1fr 46%}
.lead {min-height:570px}
h1 {font-size:76px}
:lang(zh) h1 {font-size:66px}
.receipt {padding:20px 29px 23px}
.row {margin-block:7px}
.row.total {padding-top:10px;margin-top:10px}
.dotted {margin-block:17px}
.allocation label {margin-top:16px}
.receipt-head {padding-bottom:12px}
.lede {font-size:22px}
.provenance {font-size:15px;margin-top:22px}
.mast:after {content:"tryu-ai / same-total";font:600 15px var(--mono);color:var(--blue)}
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel")
    args = parser.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch(**({"channel": args.channel} if args.channel else {}))
        for lang in ["", "zh"]:
            tab = b.new_page(viewport={"width": 1200, "height": 630}, offline=True)
            tab.goto((ROOT / lang / "index.html").as_uri())
            tab.add_style_tag(content=CARD)
            tab.evaluate("document.fonts.ready")
            a = tab.locator(".receipt").bounding_box()
            assert a["y"] + a["height"] < 616
            tab.screenshot(path=ROOT / ("preview-zh.png" if lang else "preview.png"))
            tab.close()
        b.close()
