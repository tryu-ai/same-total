"""Render social previews from the shipped UI. No network calls."""

import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
STYLE = """
body{background:#f6f6ef}
body>*:not(main), main>*:not(#pairs), #pairs>*:not(.hero), .links,.note, #direction,#subset {display:none}
#pairs{margin:0;padding:0;border:0}
main.wrap{width:auto;max-width:none;margin:0 57px}
.hero{height:570px;grid-template-columns:510px auto;gap:36px;padding:38px 0 0}
.intro h1{font-size:58px;margin:33px 0 28px;line-height:1.12}
.intro:lang(zh) h1{font-size:67px;line-height:1.22}
.intro .lead{font-size:24px;line-height:1.45;letter-spacing:-.016em}
.flag{font-size:18px;letter-spacing:.02em}
.flag span{font-size:19px}
.display{border-radius:27px;padding:29px}
.caption{font-size:21px}
#basis{font-size:16px}
.slot{padding:17px 0}
.slot>strong{font-size:50px}
.slot>span:first-child{font-size:20px}
.slot>small,.recap{font-size:16px}
.recap{padding-top:15px}
#where{position:absolute;left:57px;right:57px;bottom:32px;display:flex;justify-content:space-between;align-items:center;border-top:1px solid #b4c8bf;padding-top:16px;color:#335348;font-size:18px}
#where strong{font-size:21px;color:#15372f}
"""


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--channel")
    args = cli.parse_args()
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel=args.channel)
        p = b.new_page(viewport={"width": 1200, "height": 630}, offline=True)
        for zh in [True, False]:
            src = "zh/index.html" if zh else "index.html"
            dest = "preview-zh.png" if zh else "preview.png"
            p.goto((ROOT / src).as_uri())
            p.add_style_tag(content=STYLE)
            p.evaluate(
                """zh=>{
              document.querySelector(".flag span").textContent="=";
              document.querySelector(".lead").textContent=zh?
                "固定一张价表回放 118 万次公开请求。15 次相邻周比较中，有 5 次涨跌方向相反。":
                "At fixed prices, cost per call and per active account diverged in 5 of 15 week-to-week comparisons.";
              const f=document.createElement("div");
              f.id="where";
              const v=document.createElement("strong");
              v.textContent="Same Total   /   "+(zh?"两周复核":"Weekly check");
              f.append(v,zh?"FreeInference · Nixon 等 · CC BY 4.0 · 固定原价试算，无缓存":"FreeInference · Nixon et al. · CC BY 4.0 · Simulated, no cache");
              document.body.append(f);
            }""",
                zh,
            )
            assert p.locator(".display").bounding_box()["x"] > 540
            for t in [".display", ".intro"]:
                box = p.locator(t).bounding_box()
                assert box["height"] + box["y"] <= 550
            p.screenshot(path=ROOT / dest)
        b.close()


if __name__ == "__main__":
    main()
