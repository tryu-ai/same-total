"""Create a social preview of the two constructed cases from the standalone page."""

from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CSS = """
header.top,main>section+section,.cards button,footer{display:none}
#twins{padding-top:26px}
.wrap{width:1096px}
#twins .headline>*{font-size:17px}
h1{margin:13px 0 10px;font-size:45px}
:lang(zh-CN) h1{font-size:52px}
.dek{font-size:20px;line-height:1.42;max-width:none;margin-bottom:18px}
.spec{padding-top:16px}
.strips{padding-bottom:16px;padding-top:10px}
.strip>span{padding-block:10px}
.cards>div{padding:16px 28px}
.cards p{margin:8px 0 14px;font-size:18px;line-height:1.44}
.out{margin-bottom:0}
.out strong{font-size:50px}
#footnote{font-size:16px;line-height:1.3}
#credit{position:fixed;bottom:14px;left:52px;right:52px;display:flex;justify-content:space-between;font-size:17px;font-weight:650;color:#065f59}
"""
if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--channel")
    args = cli.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch(channel=args.channel)
        pg = b.new_page(offline=True, viewport={"width": 1200, "height": 630})
        for zh in (False, True):
            pg.goto((ROOT / ("zh/index.html" if zh else "index.html")).as_uri())
            pg.add_style_tag(content=CSS)
            pg.evaluate("""()=>{
              const bar=document.createElement("div");
              bar.id="credit";
              for(const text of ["tryu-ai.github.io/same-total/tokens/cache/","1.25 × W   /   0.05 × R"]){
                 const s=document.createElement("span");s.textContent=text;bar.append(s);
              }
              document.body.append(bar);
            }""")
            bounds = pg.locator("#footnote").bounding_box()
            assert bounds["height"] + bounds["y"] <= 580, bounds
            pg.screenshot(path=ROOT / ("preview-zh.png" if zh else "preview.png"))
        b.close()
