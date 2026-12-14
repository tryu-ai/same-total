"""Optional local artwork for link unfurls. Chrome via Playwright."""

from pathlib import Path
from playwright.sync_api import sync_playwright
from argparse import ArgumentParser

D = Path(__file__).resolve().parents[1]


def art(zh):
    def t(e, c):
        return c if zh else e

    names = [
        [1, "87.50", "87.50", "0"],
        [2, "62.50", "52.50", "+10"],
        [3, "95.00", "105.00", "−10"],
        [4, "105.00", "105.00", "0"],
    ]
    rows = "".join(
        f'<div class="row"><i>{i:02}</i><span>{a}</span><span>{b}</span><em class="{"gap" if i in [2, 3] else ""}">{delta}</em></div>'
        for i, a, b, delta in names
    )
    return f"""<!doctype html><html lang="{t("en", "zh-CN")}"><meta charset=utf-8><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f6f5f0;color:#182438;font:550 24px Arial,"PingFang SC",sans-serif}}
    main{{display:grid;grid-template-columns:545px 1fr;align-items:center;gap:30px;height:630px;padding:46px 64px 56px;background:radial-gradient(ellipse at 95% 80%,#e6eafb 1%,#f6f5f0 68%)}}
    header{{display:flex;align-items:center;margin-bottom:57px;gap:14px;font-weight:750;font-size:32px;letter-spacing:-1px}}header b{{border-radius:11px;background:#2349b0;font:bold 40px/51px Arial;color:white;text-align:center;width:51px}}
    h1{{margin:0;font-size:{t(75, 77)}px;line-height:1.13;font-weight:780;letter-spacing:-3px}}
    h1 strong{{color:#2048a7}}h1:lang(zh){{line-height:1.32}}
    p{{margin:32px 0 46px;line-height:1.48;font-size:27px;color:#46546c}}footer{{font-size:22px;color:#2048a7;font-weight:630}}
    section{{position:relative;background:white;border-radius:20px 20px 0 0;box-shadow:0 12px 36px #1b305017;transform:rotate(2.5deg)}}
    section:after{{position:absolute;content:"";inset:auto 0 -12px;height:13px;background:linear-gradient(-45deg,transparent 8px,#fff 8px) 0 0/24px 12px,linear-gradient(45deg,transparent 8px,#fff 8px) 12px 0/24px 12px}}
    h2{{margin:0;background:#ffeadc;color:#902e11;font-size:25px;padding:26px 29px 23px;border-radius:20px 20px 0 0}}
    h2 strong{{display:block;margin-top:4px;font-size:50px;letter-spacing:-1.6px}}
    .tab{{padding:15px 29px 30px}}
    .row{{display:grid;grid-template-columns:36px 1fr 1fr 1fr;align-items:center;min-height:56px;gap:12px;text-align:right;font:500 25px ui-monospace,Menlo,monospace;border-bottom:2px dashed #ebedf0}}
    i,em{{font:inherit}}i{{text-align:left;color:#626f85;font-size:19px}}
    .row:first-child{{font:600 19px Arial,"PingFang SC",sans-serif;margin:0;color:#46546c}}
    .row:last-child{{border:0;font-weight:700}}.gap{{font-weight:750;color:#902e11;padding:6px 12px;border-radius:6px;background:#ffeadc;justify-self:end}}
    </style><main><div><header><b>≠</b>Same Total</header>
    <h1>{t("Totals match.<br><strong>Two rows<br>don’t.</strong>", "合计没错。<br><strong>哪两笔错了？</strong>")}</h1>
    <p>{t("Check commissions and refunds.<br>What would justify a renewal?", "核对分成和退款。<br>这笔钱，还值得再付吗？")}</p>
    <footer>{t("Try four orders offline  →", "四笔订单 · 本地复算  →")}</footer></div>
    <section><h2>{t("Commission · four fictional orders", "销售分成 · 四笔虚构订单")}<strong>350.00 = 350.00</strong></h2>
    <div class="tab"><div class="row"><i>#</i><span>{t("Billed", "实收")}</span><span>{t("Formula", "公式")}</span><span>{t("Gap", "差异")}</span></div>{rows}
    <div class="row"><i>Σ</i><span>350.00</span><span>350.00</span><em>0</em></div></div></section></main></html>"""


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("--channel")
    with sync_playwright() as p:
        b = p.chromium.launch(channel=args.parse_args().channel)
        page = b.new_page(viewport=dict(width=1200, height=630))
        for zh in (True, False):
            page.set_content(art(zh))
            assert page.evaluate("document.documentElement.scrollHeight===630")
            page.screenshot(path=D / ("preview-zh.png" if zh else "preview.png"))
        b.close()
