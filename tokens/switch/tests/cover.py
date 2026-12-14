"""Render two 1200 × 630 previews of the shipped example, offline."""

import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parents[1]
STYLE = """
header,main>section:not(#play),footer,.actions{display:none}
.wrap{width:1088px}
.intro{padding:22px 0 2px}
#title{font-size:60px}
#lead{font-size:20px;margin-bottom:22px}
.desk{gap:9px;padding:15px 26px}
#basis{font-size:16px}
#answer{font-size:19px}
.eyebrow,.badge{font-size:17px}
#origin{position:fixed;bottom:15px;left:56px;right:56px;display:flex;justify-content:space-between;font-size:16px;font-weight:680}
"""
if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--channel")
    opt = cli.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch(channel=opt.channel)
        g = b.new_page(offline=True, viewport={"width": 1200, "height": 630})
        for zh in [0, 1]:
            g.goto((HERE / ("zh/index.html" if zh else "index.html")).as_uri())
            g.add_style_tag(content=STYLE)
            g.evaluate("""()=>{
                const strip=document.createElement("div");
                strip.id="origin";
                for (const text of ["tryu-ai.github.io/same-total/tokens/switch/","gnana70  ·  MIT   /   2026.11.10"]){
                  const span=document.createElement('span');span.textContent=text;strip.append(span);
                }
                document.body.append(strip);
            }""")
            assert g.inner_text("#hit1") == "1"
            r = g.locator("#basis").bounding_box()
            assert r["y"] + r["height"] < 586, r
            g.screenshot(path=HERE / ("preview-zh.png" if zh else "preview.png"))
        b.close()
