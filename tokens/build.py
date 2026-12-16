"""Make two self-contained pages. The captured results are public aggregates."""

import argparse
from base64 import b64encode
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://tryu-ai.github.io/same-total/tokens/"
REPO = "https://github.com/tryu-ai/same-total/tree/main/tokens"
CLOUD = "https://help.aliyun.com/zh/model-studio/"
TRACE = "https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1"
QWEN = "https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912"
NOTICE = "https://www.aliyun.com/notice/118917"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8").strip()


def page(zh):
    def t(en, cn):
        return cn if zh else en

    base = json.loads(read("study/results.json"))
    samples = [[w[:10], k["base"]["bands"]] for w, k in base["outer"].items()]
    assert len(samples) == 16 and base["outer_sum"]["base"]["rows"] == 1186253
    script = "\n".join(
        [
            read("src/math.js"),
            "const weeks = " + json.dumps(samples, separators=(",", ":")) + ";",
            read("src/ui.js"),
        ]
    )
    assert "</script" not in script.lower()
    digest = b64encode(hashlib.sha256(script.encode()).digest()).decode()
    lang = t("en", "zh-CN")
    title = t(
        "Qwen migration costs at the same 20% cache hit rate",
        "同样 20% 缓存命中，换千问更贵还是更省？",
    )
    desc = t(
        "Reprice 1,186,253 public requests under two Qwen schedules. Move the cache hits, compare weekly estimates, then check costs on your own machine.",
        "用 118 万次公开请求的长度，复算千问换型前后的模拟费用。试着改变命中分布，再在本机复核自己的三行用量。",
    )
    route = t("", "zh/")
    root = t("../", "../../")
    pic = SITE + t("preview.png", "preview-zh.png")
    hand = REPO.replace("/tree/main/", "/blob/main/") + t("/README.md", "/README.zh.md")

    def field(key, caption, value="", kind="numeric", unit="", ph=""):
        return f'<label class="field" for="{key}"><span>{caption}</span><span class="entry"><input id="{key}" type="text" inputmode="{kind}" value="{value}" placeholder="{ph}" maxlength="22" autocomplete="off" spellcheck="false"><small>{unit}</small></span></label>'

    def cite(u, label):
        return f'<a href="{html.escape(u)}" rel="noreferrer">{label}</a>'

    def badge(code, txt):
        return f'<div class="kicker"><span>{code}</span> {txt}</div>'

    week_rows = []
    for j, (week, d) in enumerate(base["outer"].items()):
        item = d["base"]
        start = week[5:10].replace("-", "/")
        aa, rr = item["prices"]["A"], item["prices"]["P"]
        changes = [100 * (rr[q] / aa[q] - 1) for q in ("mean", "actual")]
        cell = "".join(
            f'<td class="{"up" if x > 0 else "down"}">{x:+.2f}%</td>' for x in changes
        )
        week_rows.append(
            f'<tr><th scope="row">{start}</th><td>{item["rows"]:,}</td><td>{item["prompt"] / item["rows"]:,.0f}</td>{cell}</tr>'
        )
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; connect-src 'none'; object-src 'none'; img-src data:; base-uri 'none'; form-action 'none'; font-src 'none'; worker-src 'none'">
<meta name="theme-color" content="#f7f6f0">
<title>{title} | Same Total</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{SITE + route}">
<link rel="alternate" hreflang="en" href="{SITE}">
<link rel="alternate" hreflang="zh-CN" href="{SITE}zh/">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{SITE + route}">
<meta property="og:type" content="article">
<meta property="og:image" content="{pic}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E%3Crect width='40' height='40' rx='8' fill='%23133a33'/%3E%3Cpath stroke='%23d8f69e' stroke-width='5' d='M7 13h25M7 26h25'/%3E%3C/svg%3E">
<style>{read("src/style.css")}</style>
</head>
<body>
<a class="skip" href="#main">{t("Skip to experiment", "跳到实验")}</a>
<header><div class="wrap top">
<a href="{root + "index.html" + t("#en", "#zh")}" class="brand" aria-label="Same Total"><span aria-hidden="true">=</span>Same Total</a>
<nav aria-label="{t("On this page", "本页导航")}">
<a href="#replay">{t("16 weeks", "16 周复算")}</a><a href="#check">{t("Use my counts", "核对用量")}</a><a href="#pilot">{t("Trial", "验收")}</a>
<a href="{t("zh/index.html", "../index.html")}" id="switch" lang="{t("zh-CN", "en")}">{t("中文", "English")}</a>
</nav>
</div></header>
<main id="main" class="wrap">
<div class="headline">
 <div class="story">
 {badge("01", t("Qwen migration costs", "千问换型成本实验"))}
 <h1>{t("Same hit rate.<br>Will the bill <em>rise or fall?</em>", "同样的缓存命中率，<br>换模型<em>更贵还是更省？</em>")}</h1>
 <div class="route"><code>qwen-plus-2025-12-01</code><span aria-hidden="true"> → </span><code>qwen3.7-plus</code></div>
 <p>{t("Keep the inputs, outputs and weekly share of cached input tokens fixed. Move the hits between price bands. A hit on an input over 256,000 tokens is worth three times as much here.", "每周的输入、输出和命中比例都不变。命中如果发生在输入超过 256,000 个 token 的请求里，每个命中省下的钱是另一档的 3 倍。")}</p>
 <p class="where">{t("Applied to 1,186,253 top-level request lengths from FreeInference. Beijing list prices in CNY. The cache split is hypothetical.", "取自 FreeInference 的 1,186,253 次外层请求长度。按北京地域人民币原价试算，缓存分配为假设。")}</p>
 <div class="actions"><a class="primary" href="#check">{t("Check my usage", "用我的数字复核")} <span aria-hidden="true">↓</span></a><a href="#rates">{t("Prices & sources", "价格与原文")}</a></div>
 </div>
 <div class="balance" id="balance">
   <div class="eyeline"><label for="hitPct">{t("Weekly share of inputs hitting cache", "每周命中的输入 token 占比")}</label>
   <output id="hitOut" for="hitPct">20%</output></div>
   <input type="range" id="hitPct" min="0" max="100" step="1" value="20">
   <div class="rangeStops"><span>0%</span><button class="quiet" type="button" id="resetHits">{t("Restore 20%", "回到 20%")}</button><span>100%</span></div>
   <div class="axisTitle">{t("New cost relative to old cost", "换型后的费用变化")}</div>
   <div class="duo">
     <div><span><b>A</b> {t("Short first", "优先分给短输入")}</span><strong id="dear">+12.78%</strong></div>
     <div><span><b>B</b> {t("Long first", "优先分给长输入")}</span><strong id="cheap">−5.46%</strong></div>
   </div>
   <svg class="plot" viewBox="0 0 480 84" aria-hidden="true">
     <g stroke="#47625d" stroke-width="1"><path d="M44 20H436 M44 64H436"/></g>
     <g fill="#f3f7eb" font-size="18" font-weight="bold"><text x="8" y="26">A</text><text x="8" y="70">B</text></g>
     <path id="zero" d="M240 3V80" stroke="#e2ebe2" stroke-dasharray="3 3" stroke-width="1.5"/>
     <g stroke-linecap="round" stroke-width="11">
       <line id="barHigh" x1="240" x2="422" y1="20" y2="20" stroke="#ffb291"/>
       <line id="barLow" x1="240" x2="162.25" y1="64" y2="64" stroke="#ccef94"/>
     </g>
   </svg>
   <div class="plotKey"><span>{t("Lower", "省")}</span><span>{t("Old cost", "旧费用")}</span><span>{t("Higher", "贵")}</span></div>
   <div id="question" role="status">{t("To break even, at least 67.29% of all cached tokens must be on inputs over 256,000.", "要让费用不涨，全部命中里至少 67.29% 要来自长输入。")}</div>
   <p class="caption">{t("List prices only. Each week has its own hit budget. The endpoints ignore whether the prefixes can be reused.", "只按原价，每周分别分配。两端只考虑数量是否放得下，实际前缀未必能复用。")}</p>
 </div>
</div>
<aside class="notice"><div>{t("Migration window", "换型窗口")}</div>
<p>{t("Alibaba Cloud lists", "百炼公布的")} <code>qwen-plus-2025-12-01</code> {t("for retirement. The suggested replacement is", "建议替换型号是")} <code>qwen3.7-plus</code>{t(". New sales are scheduled to end on Dec 30, 2026 and service on Mar 1, 2027. Check the latest", "。计划于 2026 年 12 月 30 日停止新购，2027 年 3 月 1 日停止服务。以最新")}{" " if not zh else ""}{cite(NOTICE, t("notice", "官方公告"))}{t(" before changing a live service.", "为准。更换前还要验收效果。")}</p>
</aside>
<noscript><p>{t("The numbers and methods below remain readable. Sliders and the local calculator require JavaScript.", "静态结果和方法可直接阅读。调整滑块及本机试算需要 JavaScript。")}</p></noscript>
<section id="replay">
 <div class="sectionhead">
   {badge("02", t("A separate test without caching", "单独看无缓存的估算"))}
   <h2>{t("What changes if you price each request?", "按周平均，比逐次复算差多少？")}</h2>
   <p>{t("A rough budget picks one price band per week from that week's mean input length. The published schedule picks a band for each request. Both methods use exactly the same token counts. Try the advertised 20% reduction or the full price on the replacement only.", "粗估用每周的平均输入长度选一档，复算按每次请求的输入长度选档，两种算法用的是同一批 token。这里只调整新型号的价格，缓存另算。")}</p>
 </div>
 <div class="trial">
  <div class="paper">
    <div class="toggle" role="group" aria-label="{t("Replacement price", "新型号费率")}">
      <button data-pay="80" aria-pressed="true">{t("Pay 80%", "新型号八折")}</button>
      <button data-pay="100" aria-pressed="false">{t("Full price", "新型号原价")}</button>
    </div>
    <div class="totals">
     <div><span>{t("By weekly mean", "按周均长度")}</span><strong id="approx">−30.48%</strong><small id="amtsA">¥485,758 → ¥337,719</small></div>
     <div><span>{t("By request", "逐次选档")}</span><strong id="actual">−2.18%</strong><small id="amtsR">¥703,908 → ¥688,555</small></div>
    </div>
    <p class="verdict" id="weekText" role="status">{t("Both estimates point down in total. The weekly shortcut overstates the drop by 28.29 percentage points.", "两种算法合计都下降。按周平均会把降幅多算 28.29 个百分点。")}</p>
    <p class="muted">{t("Each percentage uses its own old-cost estimate. Percentages are computed before rounding. No discount entitlement is assumed.", "两列分别以各自估算的旧费用为分母，百分比在舍入前计算。实际优惠需按账号核实。")}</p>
  </div>
  <div class="explain">
    <h3>{t("What the average lost", "平均数漏掉了什么")}</h3>
    <p>{t("None of the 16 weekly means exceeded 256,000. Yet 251,766 requests did. They accounted for more than half the input tokens. At list price the replacement is cheaper on the middle band, but can cost more on either side.", "16 周的平均输入都没超过 256,000，实际却有 251,766 次请求超过这条线，占了过半输入 token。换型后，中间一档原价下降，另外两档都可能变贵。")}</p>
    <p>{t("For these lengths, a uniform price at or below 81.78% of the replacement list price keeps total cost from rising. A different workload moves this line.", "在这批长度下，新型号按原价的约 81.78% 付费能打平。换一批请求，分界点就会变。")}</p>
    <a href="#methods">{t("Limits and checks", "数据范围和复验")} ↓</a>
  </div>
 </div>
 <details class="tableDetails"><summary>{t("Check all 16 weeks", "看 16 周的明细")}</summary>
 <div class="scrollbox" tabindex="0" role="region" aria-label="{t("Changes by week", "逐周费率变化")}">
 <table><caption>{t("Weeks starting in 2026. Changes vs the old model. Mean input shown to the nearest token.", "2026 年各周的起始日。百分比均相对旧型号，平均输入显示到整数。")}</caption><thead><tr>
 <th scope="col">{t("Week of", "周起始")}</th><th scope="col">{t("Calls", "请求数")}</th><th scope="col">{t("Mean input", "平均输入")}</th><th scope="col">{t("Rough", "周均估算")}</th><th scope="col">{t("Per call", "逐次计价")}</th></tr></thead>
 <tbody id="weekRows">{"".join(week_rows)}</tbody></table>
 </div></details>
</section>

<section id="check" class="local">
 {badge("03", t("Local calculator", "本机复算"))}
 <h2>{t("What would my traffic cost?", "换成我的用量，会差多少？")}</h2>
 <p class="summary">{t("Use a single period with the same scope. The default compares the retiring snapshot with its proposed replacement. It is a price test with lengths held fixed. Use trial bills below if the requests change.", "给同一时期、同一业务范围的请求换两套单价。这里固定输入和输出长度。若新型号会改写任务过程，去下方填实际试跑结果。")}</p>
 <div class="inputlayout">
 <div class="editor">
   <h3>{t("Request counts or three band totals", "逐次用量或三行分档合计")}</h3>
   <div class="samples" role="group" aria-label="{t("Test data", "演示数据")}">
    <button data-example="a" aria-pressed="true">{t("Long output first", "长回答在前")}</button>
    <button data-example="b" aria-pressed="false">{t("Swap outputs", "交换回答")}</button>
    <button data-example="edge" aria-pressed="false">{t("Boundaries", "边界值")}</button>
   </div>
   <label for="block" class="soft-label">{t("Plain CSV with the exact header shown", "只放计数，保留示例的英文表头")}</label>
   <textarea rows="5" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" id="block" aria-describedby="rules">{read("examples/answer-on-short.csv")}</textarea>
   <div class="actions tool">
    <label class="file"><span>{t("Open counts", "打开计数表")}</span><input type="file" id="file" accept="text/csv,.csv" aria-label="{t("Open CSV from device", "打开本机 CSV")}"></label>
    <button id="blank" class="textbtn">{t("Clear", "清空")}</button>
    <button id="compute" class="primary">{t("Recalculate", "复算")}</button>
   </div>
   <p class="muted" id="rules">{t("Up to 200,000 rows and 4 MB. Numbers only. Do not paste prompts, IDs or keys. This self-contained page makes no background requests. External links open only on click.", "最多 20 万行、4 MB，只接受数值。不要粘贴对话、标识或密钥。页面不上传数字，外部链接仅在点击时打开。")}</p>
   <aside class="puzzle" id="pairNote">
     <h4>{t("Two calls, one token apart", "两个请求，输入只差一个 token")}</h4>
     <p>{t("Try swapping the outputs. The longer response moves from one input band to another. Both histograms stay the same. At 80% of list the price change switches direction.", "点一下「交换回答」。长回答换到另一个输入档位，各自的长度分布完全相同。按新型号八折试算，费用的涨跌会反过来。")}</p>
    </aside>
    <details><summary>{t("How to prepare counts", "怎样从日志整理用量")}</summary>
    <p>{t("Use provider-reported total input and output tokens, one row per billed API call. Include retries. Keep zero-output calls. Separate regions, models, thinking modes and plans. Exclude tools and other charges. Decimal counts and extra columns are rejected.", "每次计费调用一行，使用接口返回的总输入和输出 token 数。保留重试和零输出，按地域、型号、思考模式和套餐拆开。其他工具费另算。请勿加千位分隔符、小数或其他列。")}</p>
    <p>{t("For larger files, run the", "文件较大时，可先运行")}{cite("https://github.com/tryu-ai/same-total/blob/main/tokens/summarize.py", t(" local reducer", "本机汇总脚本"))}{t(" and paste its three rows. Keep zero rows for empty bands.", "，粘贴它输出的三行汇总。空档也保留零值。")}</p>
    <pre tabindex="0">{read("examples/summary.csv")}</pre>
    <p>{t("Order matters. In the first two examples, even the full input and output histograms match. Only their pairing changes.", "前两个例子连输入和输出的长度分布都一样，只有两份回答分别属于哪次请求发生了变化。")}</p>
   </details>
 </div>
 <div class="receipt">
  <div class="labelrow"><h3>{t("Cost check", "费用复核单")}</h3><span id="origin">{t("Example", "示例")}</span></div>
  <div role="group" aria-label="{t("Price basis", "选用的价格")}" class="toggle wraptog">
   <button data-method="price" aria-pressed="true">{t("Price only", "按价格")}</button>
   <button data-method="cache" aria-pressed="false">{t("List + cache", "原价与隐式缓存")}</button>
  </div>
  <div class="prior">
   {field("billed", t("Old cost for these same calls, optional", "同一批调用的旧费用，选填"), kind="decimal", unit="¥", ph=t("Blank uses the old list price", "留空按旧快照原价算"))}
   <p class="muted">{t("If the old service had cache hits or discounts, use its verified total for the exact same requests. Count model input and output fees only.", "若旧服务已有缓存或折扣，例如使用 qwen-plus 别名，请填同批次实付。只计模型输入和输出费用。")}</p>
  </div>
  <div id="priceOpts">
   <div class="eyeline"><label for="pay">{t("Share of replacement list price paid", "新型号实付占原价")}</label><output id="payText" for="pay">80%</output></div>
   <input type="range" min="0" max="100" step="1" id="pay" value="80">
   <div class="rangeStops"><button data-discount="80" class="quiet">{t("Pay 80%", "八折")}</button><button data-discount="100" class="quiet">{t("List price", "原价")}</button></div>
  </div>
  <div id="cacheOpts" hidden>
   {field("hits", t("All implicit input hits", "隐式命中的输入总数"), "0")}
   {field("longHits", t("Of those, on inputs over 256,000", "其中输入超过 256,000 的命中数"), ph=t("Leave blank for bounds", "留空时给出区间"))}
   <p class="muted">{t("Replacement only, no promotional price. Count tokens, not requests. The second count is part of the first.", "仅计新型号，使用原价。单位是 token，第二行包含在第一行内。")}</p>
  </div>
  <div class="status" role="alert" id="err" hidden></div>
  <div id="calculated" aria-live="polite">
    <p id="summary"></p>
    <dl class="receiptlist"><div><dt id="oldBasis">{t("Old rate", "旧型号")}</dt><dd id="costOld">¥0.4536024</dd></div>
    <div><dt>{t("Replacement", "新型号")}</dt><dd id="costNew">¥0.4928016</dd></div>
    <div class="change"><dt>{t("Change", "变化")}</dt><dd id="rateDelta">+8.64%</dd></div></dl>
    <p id="conclusion"></p><p class="muted" id="why"></p>
  </div>
  <div class="actions tool"><button id="reduce">{t("Save three-row CSV", "导出三行汇总")}</button>
   <button id="receipt">{t("Print check", "打印复核单")}</button></div>
  <div id="bandsWrap">
    <table class="mini"><caption>{t("Numeric totals by input band", "按输入档位汇总")}</caption>
     <thead><tr><th scope="col">{t("Band", "档位")}</th><th scope="col">{t("Calls", "请求")}</th><th scope="col">{t("Input", "输入")}</th><th scope="col">{t("Output", "输出")}</th></tr></thead>
     <tbody id="parts"></tbody>
    </table>
    <p id="printBasis" class="muted"></p>
  </div>
 </div>
 </div>
 <p class="muted accounting">{t("This checks arithmetic only. A price band does not guarantee the model accepts the requested lengths. Three rows cannot validate individual limits or recover a missing cache split.", "这里只复算价格。落在某一计费档内并不能保证模型支持该请求长度。三行汇总也无法校验单次请求上限或还原缓存分布。")}</p>
</section>
<section id="pilot">
 {badge("04", t("Acceptance check", "同一批任务验收"))}
 <h2>{t("What did a successful task cost?", "每完成一件合格的任务，要花多少？")}</h2>
 <p class="summary">{t("Run the same assigned tasks under both models with one acceptance rule. Include all calls, retries and tool charges in each total. The example below is invented and independent of the public workload.", "两个版本用同一批任务和验收标准。两边都算上失败、重试与工具费。下方是独立虚构例子，和上方的公开记录无关。")}</p>
 <div class="trial">
  <div class="paper">
   <div class="grid">
    {field("size", t("Assigned tasks", "派发任务总数"), "100")}
    {field("shared", t("Both passed", "两边都合格"), "80")}
    {field("lost", t("Old only", "仅旧版合格"), "10")}
    {field("won", t("New only", "仅新版合格"), "5")}
    {field("paidOld", t("Old total", "旧版总费用"), "300", "decimal", "¥")}
    {field("paidNew", t("New total", "新版总费用"), "296", "decimal", "¥")}
   </div>
   {field("wage", t("Extra review cost per hour", "额外复核的每小时成本"), "120", "decimal", "¥")}
   <div class="actions tool"><button id="pilotReset">{t("Reset example", "恢复示例")}</button>
    <button id="pilotPrint">{t("Print trial", "打印验收单")}</button></div>
   <p class="muted">{t("Use 0 for an unknown hourly cost. The labor threshold is then omitted.", "工时价格未知时填零，暂不计算工时上限。")}</p>
  </div>
  <div class="explain pilot">
    <div class="labelrow"><h3>{t("Accepted work", "验收结果")}</h3><span id="pilotOrigin">{t("Example", "示例")}</span></div>
    <div id="pilotError" class="status" role="alert" hidden></div>
    <div id="pOut" aria-live="polite">
     <div class="totals">
       <div><span>{t("Old cost per pass", "旧版每件")}</span><strong id="unitOld">¥3.33</strong><small id="nOld">90 / 100</small></div>
       <div><span>{t("New cost per pass", "新版每件")}</span><strong id="unitNew">¥3.48</strong><small id="nNew">85 / 100</small></div>
     </div>
     <p id="unitResult">{t("The new run costs less in total but more per accepted task.", "新版总费用低了，平均每件合格任务反而更贵。")}</p>
     <p id="labor"></p><p id="lostWork" class="muted"></p>
    </div>
    <p class="muted">{t("Review the tasks that only the old model passed. Accepted tasks may have different values, and one run cannot establish reliability.", "优先检查只有旧版通过的任务。不同任务价值可能不同，一次试跑也无法证明可靠性。")}</p>
  </div>
 </div>
 <div class="actions"><a id="teamShares" href="{t("assign/index.html","../assign/zh/index.html")}">{t("One shared key. Who pays the $47.50?", "两个团队共用一把密钥，47.50 美元谁付大头？")} ↗</a></div>
 <div class="actions"><a id="cachePremium" href="{t("cache/index.html","../cache/zh/index.html")}">{t("Gemini 4 · Same hit rate. Should both write?", "Gemini 4 · 同样命中 25%，都该写缓存吗？")} ↗</a></div>
 <div class="actions"><a id="switchDeadline" href="{t("switch/index.html", "../switch/zh/index.html")}">{t("Gemini 4 · Five correct. How many on time?", "Gemini 4 · 五次都答对，几次赶得上？")} ↗</a></div>
 <div class="actions"><a id="accountWeeks" href="{t("week/index.html", "../week/zh/index.html")}">{t("After rollout, did weekly cost per account follow cost per call?", "上线后，单次费用和每个活跃账号的周费用同向吗？")} ↗</a></div>
</section>
<section id="rates">
 {badge("05", t("Price table", "计价依据"))}
 <h2>{t("Read each price pair as input / output", "每一档的输入价和输出价")}</h2>
 <p class="summary">{t("North China 2 (Beijing), CNY per million tokens, standard real-time, non-thinking. The input length of a single call sets the rates for that entire call. One K in this price table is 1,000.", "华北 2（北京）地域，实时推理、非思考模式，单位为人民币元每百万 token。输入长度决定整次请求的计价档位，表里的 1K 等于 1,000。")}</p>
 <div class="scrollbox" tabindex="0" role="region" aria-label="{t("List prices", "原价表")}">
 <table><caption>{t("List prices checked on Dec 14, 2026", "核对日期为 2026 年 12 月 14 日")}</caption>
  <thead><tr>
   <th scope="col">{t("Input tokens", "单次输入")}</th><th scope="col">{t("Old", "旧型号")}</th><th scope="col">{t("New", "新型号")}</th><th scope="col">{t("New implicit hit", "新版隐式命中")}</th></tr></thead>
  <tbody>
  <tr><th scope="row">1 – 128,000</th><td>0.8 / 2</td><td>2 / 8</td><td>0.4</td></tr>
  <tr><th scope="row">128,001 – 256,000</th><td>2.4 / 20</td><td>2 / 8</td><td>0.4</td></tr>
  <tr><th scope="row">256,001 – 1,000,000</th><td>4.8 / 48</td><td>6 / 24</td><td>1.2</td></tr></tbody></table></div>
 <p>{cite(CLOUD + "qwen-plus", "qwen-plus-2025-12-01")} {t("uses the old snapshot's non-thinking rates. The rolling alias has different caching support. See the", "采用旧快照的非思考单价，滚动别名支持的缓存功能不同。对照")} {cite(CLOUD + "qwen3-7-plus", "qwen3.7-plus")} {t("model card,", "价格、")}{cite(CLOUD + "context-cache", t(" cache policy", "缓存说明"))}{t(" and", "及")}{cite(CLOUD + "model-pricing", t(" tier table", "分档价格"))}{t(". Batch, explicit writes, plans, credits, discounts on cached calls and final rounding are excluded.", "。这里不含批量、显式写入、资源包、免费额度、缓存与优惠叠加、最终舍入。")}</p>
 <p>{t("The event dates refer to", "日期按")}{cite(CLOUD + "model-depreciation", t(" Alibaba Cloud's published schedule", "百炼下线计划"))}{t(". These figures reconstruct no customer's invoice. Verify your actual", "核对。模拟数据不代表任何客户的实际费用。上线决策应核对")}{cite(CLOUD + "bill-query-and-cost-management", t(" billing details", "实际账单"))}{t(" and retest task outcomes.", "，并重新验证任务结果。")}</p>
</section>
<section id="methods">
 {badge("06", t("Evidence and limits", "来源与局限"))}
 <h2>{t("Where the effect disappears", "什么时候不需要这么细算？")}</h2>
 <p class="summary">{t("All 269,681 requests in the four", "四组")}{cite(QWEN, t(" Qwen-Bailian traces", "百炼公开负载"))}{t(" stayed within the first band. A mean-based calculation worked there. Check the band counts before investing in new reporting.", "的 269,681 次请求都留在第一档，按平均长度粗估也能算对。先检查有无跨档，再决定是否值得改报表。")}</p>
 <details open>
  <summary>{t("Which traffic was included?", "主实验用了哪些记录？")}</summary>
  <p>{t("The 16 weeks in the", "使用")}{cite(TRACE, t(" FreeInference release", " FreeInference 公布的 16 周数据"))}{t(" span May 17 through Sep 5, 2026. Its 12,002 outer sessions include 1,186,582 top-level requests. Four failed the count filter and 325 exceeded the schedule's input ceiling. We keep 4,363 zero-output calls. Counted lengths come from the providers. No conversations are served here.", "，覆盖 2026 年 5 月 17 日至 9 月 5 日。12,002 个外层会话包含 1,186,582 次外层请求。4 次未通过计数筛选，325 次输入超出价表上限，保留 4,363 次零输出调用。采用原服务商记录的长度，网页不含会话内容。")}</p>
  <p>{t("At full price, mean-based estimates point the wrong way in 9 of 16 weeks. Including 35,617 nested requests changes this to 8. Restricting totals and output lengths leaves 9. Paying 80% removes all 9 direction errors on the outer data, but the estimated magnitude remains off.", "原价下，按周平均估算有 9 周判断反向。加入 35,617 次嵌套请求后为 8 周。额外限制输入、输出与总长度后仍为 9 周。用八折试算，外层数据没有方向错误，但幅度仍会算错。")}</p>
 </details>
 <details>
  <summary>{t("Why can the same cache rate give two answers?", "同样的命中率为什么有两个结果？")}</summary>
  <p>{t("A million implicit hits save ¥1.6 in the shorter bands and ¥4.8 above 256,000. Each week we round the chosen share of input tokens to a whole number and fill one side to capacity, then the other. At 20% this gives 41,773,159,626 hits. At least 28,109,060,951 must land above 256,000 for the list-price test to break even.", "每百万个隐式命中的 token 在两档较短输入中省 1.6 元，在超过 256,000 的输入中省 4.8 元。每周把设定比例乘输入总数，四舍五入到整数，先填满一边再分给另一边。20% 时共 41,773,159,626 个命中，至少 28,109,060,951 个要来自长输入，原价方案才不更贵。")}</p>
  <p>{t("This is a separate, post-analysis scenario. These are count bounds, not a prediction of cacheability. Prefix reuse, eligibility, expiry and retries matter. The two-call swap is a constructed example. Reordering outputs alone did not reverse the list-price ranking in any of the 16 weeks.", "这是事后增加的数量边界分析。实际命中还取决于前缀复用、计费资格、过期和重试。交换回答是构造的例子。在这 16 周中，只重排输出长度，没有任何一周能改变原价下的高低关系。")}</p>
 </details>
 <details>
  <summary>{t("What this comparison leaves out", "为什么不能直接据此换型？")}</summary>
  <p>{t("Repricing one service's lengths does not measure either Qwen model. Tokenization, output length, number of calls, tool use, latency and acceptance rates may all change. Some recorded lengths are outside model limits. This is one service, not a market sample. The 80% option is a conditional scenario. Check the offer, account, region and dates yourself before using it for a decision.", "这里只给一个服务的请求长度换单价，没有调用两个千问型号。分词、输出长度、调用次数、工具费、时延与通过率都可能变化，部分长度可能超出实际模型限制。单一服务的样本无法代表整个市场。八折是条件试算，实际以活动条款、账号、地域和时间为准。")}</p>
 </details>
 <p class="credit">{t("Source counts transformed from work by", "计数来自")} William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi &amp; Juncheng Yang (2026). {cite("https://arxiv.org/abs/2612.11778", t("Study", "原文"))} · {cite("https://arxiv.org/abs/2608.13573", t("Related work", "相关研究"))} · {cite("https://creativecommons.org/licenses/by/4.0/", "CC BY 4.0")}{t(". Weekly bands and price calculations are our own. These authors do not endorse this experiment.", "。已按周和输入档位重新汇总、计算。原作者未为本实验背书。")}</p>
 <div class="actions"><a href="{hand}">{t("Method, tests and reuse", "方法、验证和复用")}</a> <a href="{REPO}/study">{t("Source tables", "复算数据")}</a> <a href="{REPO}/examples">{t("CSV examples", "CSV 样例")}</a></div>
</section>
<div class="reply">
 <p>{t("Missing a billing field?", "用完发现还缺一个字段？")} {cite("https://github.com/tryu-ai/same-total/issues/new?title=Token%20bands%20%7C%20", t("Describe it with invented numbers", "用虚构数字描述这个例子"))}{t(". GitHub issues are public. Omit real usage logs, customer details and credentials.", "。GitHub 讨论公开。请勿附真实日志、客户资料和任何凭据。")}</p>
</div>
</main>
<footer class="wrap"><a href="{root + "index.html" + t("#en", "#zh")}">Same Total</a> <span>{t("Independent open-source experiment", "独立开源实验")}</span> <a href="{REPO}">GitHub ↗</a></footer>
<script>{script}</script>
</body>
</html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for zh in (False, True):
        target = ROOT / ("zh/index.html" if zh else "index.html")
        source = page(zh)
        if args.check:
            if target.read_text(encoding="utf-8") != source:
                raise SystemExit(f"Rebuild {target.name}")
        else:
            target.parent.mkdir(exist_ok=True)
            target.write_text(source, encoding="utf-8")
