"""Build two standalone pages. Only aggregate data and invented examples are embedded."""

import argparse
from base64 import b64encode
import hashlib
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = "https://tryu-ai.github.io/same-total/tokens/week/"
REPO = "https://github.com/tryu-ai/same-total/tree/main/tokens/week"
TRACE = "https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1"
AIR = "https://aws.amazon.com/blogs/machine-learning/how-airbnb-uses-cost-per-task-to-operate-coding-agents-on-amazon-bedrock/"
DOCS = "https://docs.github.com/en/copilot/reference/copilot-usage-metrics/metrics-api-fields"
PRICE = "https://help.aliyun.com/zh/model-studio/model-pricing"


def read(f):
    return (HERE / f).read_text(encoding="utf8").strip()


def content():
    study = json.loads(read("../study/weeks.json"))
    assert len(study["weeks"]) == 16

    def vals(r):
        assert r["e7"] < 2**53
        return [r["active"], r["calls"], str(r["e7"])]

    d = {}
    for k in ("A", "R"):
        run = study["base"][k]
        seq = []
        for j, z in enumerate(run["intervals"]):
            prev, later = run["weekly"][j : j + 2]
            rec = [vals(prev), vals(later)]
            if z["common"]:
                a, b = (z["common"][g] for g in ("earlier", "later"))
                assert a["active"] == b["active"] >= 10
                rec.extend((vals(a), vals(b)))
            seq.append(dict(rows=rec, drop=z["without_largest"]))
        d[k] = seq
    return dict(
        starts=[w[5:10].replace("-", "/") for w in study["weeks"]],
        pairs=d,
        demo={n: read("examples/" + n + ".csv") for n in ("money", "credits")},
    )


def page(zh):
    def t(a, b):
        return b if zh else a

    def link(url, word):
        return f'<a href="{html.escape(url, quote=True)}">{word}</a>'

    def flag(num, label):
        return f'<p class="flag"><span>{num}</span>{label}</p>'

    def pick(group, seq, default=0):
        return "".join(
            f'<button type="button" data-{group}="{v}" aria-pressed="{str(j == default).lower()}">{s}</button>'
            for j, (v, s) in enumerate(seq)
        )

    def numeric(key, label, extra=""):
        return f'<label>{label}<input id="{key}" type="text" inputmode="decimal" maxlength="28" autocomplete="off" spellcheck="false" {extra}></label>'

    def numrow(id):
        label = t("Week " + str(id % 2 + 1), "第" + str(id % 2 + 1) + "周")
        if id > 1:
            label += t(" · both", " · 共同")
        return f"""<div class="inputrow" role="group" aria-labelledby="week{id}" id="grp{id}">
          <span id="week{id}">{label}</span>
          {numeric("a" + str(id), t("Accounts", "账号数"))}
          {numeric("n" + str(id), f'<span class="usageUnit">{t("Calls", "请求数")}</span>')}
          {numeric("m" + str(id), f'<span class="feeUnit">{t("Amount", "金额")}</span>')}
        </div>"""

    data = content()
    script = "\n".join(
        [
            read("src/compute.js"),
            "const SOURCE=" + json.dumps(data, separators=(",", ":")) + ";",
            read("src/ui.js"),
        ]
    )
    assert "</script" not in script.lower()
    h = b64encode(hashlib.sha256(script.encode()).digest()).decode()
    title = t("A cost check for two weeks of AI usage", "两周 AI 费用复核")
    desc = t(
        "Measure cost per call, cost per active account and spend for accounts present in both weeks. Bring four totals. Includes local GitHub Copilot AI credit preparation.",
        "单次涨跌，能预测一周费用吗？比较单次、每个活跃账号和连续两周出现的账号。支持按本地汇总核算 GitHub Copilot AI 积分。",
    )
    lang = t("en", "zh-CN")
    path = t("", "zh/")
    back = t("../", "../../")
    switch = t("zh/index.html", "../index.html")
    route = t("../index.html", "../../zh/index.html")
    how = t(REPO, REPO.replace("/tree/main/", "/blob/main/") + "/README.zh.md")
    local = t("", "../")

    def tile(key, label):
        return f'<div class="tile"><span>{label}</span><strong id="{key}">–</strong><small id="{key}Meta"></small></div>'

    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{h}'; style-src 'unsafe-inline'; connect-src 'none'; img-src data:; form-action 'none'; base-uri 'none'; frame-src 'none'; object-src 'none'">
<meta name="theme-color" content="#f6f6ef">
<title>{title} | Same Total</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{SITE + path}">
<link rel="alternate" hreflang="zh-CN" href="{SITE}zh/">
<link rel="alternate" hreflang="en" href="{SITE}">
<meta property="og:title" content="{title} | Same Total">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE + path}">
<meta property="og:image" content="{SITE}preview{t("", "-zh")}.png">
<meta property="og:image:height" content="630"><meta property="og:image:width" content="1200">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 50 50'%3E%3Crect width='50' height='50' rx='12' fill='%2300694D'/%3E%3Cpath stroke='%23D5FA9F' stroke-width='6' d='M11 18H39M11 32H39'/%3E%3C/svg%3E">
<style>{read("src/style.css")}</style>
</head>
<body>
<a class="skip" href="#main">{t("Skip to results", "跳到结果")}</a>
<header><div class="wrap"><a class="mark" href="{route}" aria-label="{t("Same Total, pricing study", "Same Total 迁移定价")}"><span aria-hidden="true">=</span>Same Total</a>
<nav aria-label="{t("Sections", "目录")}"><a href="#pairs">{t("16 weeks", "16 周")}</a><a href="#both">{t("Overlap", "相同账号")}</a><a href="#check">{t("My data", "我的数字")}</a><a href="#how">{t("Method", "方法")}</a><a href="{switch}" id="lang" lang="{t("zh-CN", "en")}">{t("中文", "English")}</a></nav></div></header>
<main id="main" class="wrap">
<noscript><style>.display,.strip,.pairStory,#check{{display:none}}</style>{t("The calculator needs JavaScript. See the linked table without it.", "交互需要 JavaScript。原始汇总表无需运行脚本。")} {link(back + "study/weeks.csv", t("View table", "打开数据"))}</noscript>
<section id="pairs">
<div class="hero">
 <div class="intro">{flag("01", t("Two weeks of AI usage", "两周 AI 费用复核"))}
 <h1>{t("Pricier calls.<br><em>A cheaper week?</em>", "单次更贵，<br><em>一周反而省钱？</em>")}</h1>
 <p class="lead">{t("With fixed prices and 16 weeks of public request lengths, cost per call and weekly cost per active account moved in opposite directions in 5 of 15 comparisons.", "用一张价表给 16 周的公开请求长度计价。15 次相邻周比较中，单次费用与每个活跃账号的周费用有 5 次反向变化。")}</p>
 <div class="links"><a class="action" href="#check">{t("Check two weeks", "复核两周数字")} <span aria-hidden="true">↘</span></a><a class="under" href="#both">{t("Compare the same accounts", "换成同一批账号")}</a></div>
 <p class="note">{t("Initial count at qwen3.7-plus list prices. Simulated, without cache or discounts.", "主结果按 qwen3.7-plus 北京原价，不含缓存或折扣。金额为试算。")}</p>
 </div>
 <div class="display" id="display">
  <div class="caption"><b>{t("Weeks starting", "两周开始日")}</b><span id="weekDates">05/24 → 05/31</span></div>
  <p id="basis"></p>
  <div id="moments" aria-live="polite" aria-atomic="true">
   <div class="slot"><span>{t("Per call", "每次请求")}</span><strong id="callChange">+1.42%</strong><small id="callLine"></small><span class="spark" id="callGraph" aria-hidden="true"></span></div>
   <div class="slot"><span>{t("Per active account", "每个活跃账号")}</span><strong id="userChange">−48.17%</strong><small id="userLine"></small><span class="spark" id="userGraph" aria-hidden="true"></span></div>
  </div>
  <div class="recap"><span id="counts"></span><b id="strength"></b></div>
  <div class="small" id="direction"></div><div class="small" id="subset"></div>
 </div>
</div>
<div class="panel strip">
  <div class="split start"><div><h2 class="smallTitle">{t("Pick any two neighboring weeks", "任选一对相邻周")}</h2>
  <p id="rangeNote" class="small">{t("The first opposing pair is selected. Each number is the start of the later week in 2026.", "默认选中第一组反向变化。每个日期是后一周的开始日，年份为 2026。")}</p></div>
  <div class="tabs" role="group" aria-label="{t("Fixed price schedule", "固定价表")}">{pick("plan", [("R", "qwen3.7-plus"), ("A", "qwen-plus-2025-12-01")])}</div></div>
  <div class="weekChoices" id="choices" role="group" aria-labelledby="rangeNote"></div>
  <div class="split footerLine"><div class="selects"><span>{t("Minimum change on each side", "两项各自至少变化")}</span><div class="tabs" role="group" aria-label="{t("Minimum movement on both metrics", "两项最低变化幅度")}">{pick("min", [(0, "0%"), (1, "1%"), (5, "5%")])}</div></div>
  <span class="flipCount" aria-live="polite" id="flips"></span></div>
  <div class="tailnote"><p id="stripText" class="small"></p><button id="loadWeeks" class="textLink" type="button">{t("Open selected weeks below", "把选中两周带入复核单")} ↓</button></div>
</div>
</section>
<section id="both">
 <div class="sectionhead">
 {flag("02", t("Hold the group fixed", "固定同一批账号"))}
 <h2>{t("Which average fell?", "同一批账号也省了吗？")}</h2>
 <p class="lead">{t("For the weeks starting June 14 and 21, the average fell across all active accounts. Follow only the 19 labels present in both weeks and it rose.", "单看 6 月 14 日和 21 日起的两周，全部活跃账号的平均费用降了。只看两周都出现的 19 个账号，平均费用却涨了。")}</p>
 </div>
 <div class="pairStory panel">
  <div class="pairVisual">
   <div class="split"><h3>{t("Every square is one active label", "每格代表一个活跃账号")}</h3><b class="fixed">R · qwen3.7-plus</b></div>
   <div class="legend"><span class="both">{t("Both weeks", "两周都出现")}</span><span class="one">{t("One week only", "仅出现一周")}</span></div>
   <div id="squares"></div>
   <div class="tabs" role="group" aria-label="{t("Accounts included", "计入哪些账号")}">{pick("cohort", [("all", t("All active", "全部活跃")), ("matched", t("Present in both", "两周都出现"))])}</div>
  </div>
  <div class="pairStats" aria-live="polite" aria-atomic="true">
    <div id="cohortResult"></div>
    <p id="cohortNote"></p>
    <div class="lineFormula"><div><span>{t("Calls / account", "每账号请求")}</span><strong id="frequency"></strong></div><span aria-hidden="true">×</span><div><span>{t("Cost / call", "单次费用")}</span><strong id="perCall"></strong></div></div>
    <small>{t("Multiply the two ratios, not the percentage changes.", "两项周比相乘，得到平均费用的周比。")}</small>
  </div>
 </div>
 <p class="small important">{t("This is the one reversal between the all-active and matched averages in 11 eligible comparisons at schedule R. The other four comparisons have fewer than ten shared labels. More usage can be valuable. The logs say nothing about the quality of the work.", "按 R 价表，有 11 对周的共同账号数达到 10。只有这 1 对出现全体均值与共同账号均值反向。其余 4 对未展示共同组。用得更多可能带来价值，记录没有说明工作质量。")}</p>
</section>

<section id="check">
 <div class="sectionhead">
 {flag("03", t("Offline check", "离线复核"))}
 <h2 tabindex="-1" id="checkTitle">{t("Bring four rows", "只需要四行数字")}</h2>
 <p class="lead">{t("Use the same reporting scope, units and seven-day window length. Two rows describe everyone. Two describe the same account labels seen in both weeks.", "统一范围、币种和七天窗口。前两行看所有账号，后两行只看连续两周都出现的账号。")}</p>
 </div>
 <div class="split preset"><div class="tabs" role="group" aria-label="{t("Load an example", "载入样例")}">{pick("example", [("money", t("Call example", "请求算例")), ("credits", t("Copilot example", "Copilot 算例")), ("june", t("June replay", "六月回放"))], 0)}</div>
 <button class="textLink" id="empty" type="button">{t("Clear numbers", "清空数字")}</button></div>
 <details class="help" id="instructions">
  <summary>{t("Prepare numbers from two CSVs or Copilot NDJSON", "从两个 CSV 或 Copilot 报表生成汇总")}</summary>
  <p>{t("Prepare the file on a trusted machine with Python 3.11 or newer. The script makes no API calls. Use authorized local exports. Leave names, account tags, raw logs and credentials out of this page.", "在可信设备上用 Python 3.11 以上版本处理已获授权的本机文件。脚本不访问 API。请勿向页面提供姓名、账号、原始使用报表、日志或密钥。")}</p>
  <p>{link(local + "prep.py", t("Local script", "本地脚本"))} · {link(local + "examples/first.csv", t("Week 1", "第一周"))} · {link(local + "examples/second.csv", t("Week 2", "第二周"))} · {link(local + "examples/sample.ndjson", t("Synthetic Copilot sample", "虚构 Copilot 样例"))}</p>
  <pre><code>python3 prep.py calls first.csv second.csv &gt; four.csv
python3 prep.py copilot 2026-09-14 sample.ndjson &gt; ai.csv</code></pre>
  <p>{t("One call CSV per week. Use tag,calls,amount with one stable anonymous tag per account. For Copilot, give the first day of a two-week window and all per-user report parts for one scope. Each unit is one account with a record on one day, even if its AI credits are zero. AI credits describe consumption. Check billing separately.", "每周一张请求表，表头 tag,calls,amount。每个账号一行，两周用同一个匿名编号。Copilot 传入所选 14 天的首日和同一组织或企业的所有逐人报表分片。一条账号日记录计一个单位，含零积分记录。积分用于分析消耗，实际扣费另核。")}</p>
 </details>
 <div class="panel work">
  <div class="entry">
   <div class="split"><h3>{t("Two seven-day periods", "两个七天周期")}</h3><span id="origin"></span></div>
   <div class="tabs mode" role="group" aria-label="{t("Measure", "复核口径")}">{pick("mode", [("money", t("Money & calls", "金额与请求")), ("credits", t("AI credits & account-days", "AI 积分与账号日"))])}</div>
   <p id="modeInfo" class="small"></p>
   <fieldset><legend id="allTitle">{t("All active accounts", "全部活跃账号")}</legend>
   {numrow(0)}{numrow(1)}
   </fieldset>
   <label class="toggle"><input type="checkbox" id="paired" checked>{t("I have totals for labels present in both weeks", "有两周都出现的账号汇总")}</label>
   <fieldset id="commonRows"><legend>{t("The same labels in both rows", "共同组，两行用相同账号")}</legend>
   {numrow(2)}{numrow(3)}
   </fieldset>
   <div class="filearea">
    <label class="fileLabel" for="upload">{t("Read summary CSV", "读取汇总 CSV")}</label>
    <input id="upload" type="file" accept=".csv,text/csv" aria-describedby="privacy">
    <button id="save" type="button" class="textLink">{t("Save summary", "保存汇总")}</button>
   </div>
   <p class="small" id="privacy">{t("Summary rows only. Checks run here, without uploads or analytics. The page does not save inputs. A saved CSV or printout contains figures.", "只接收汇总。页面在本机计算，无上传或统计脚本。页面本身不保存输入。保存或打印时会包含汇总数字。")}</p>
   <p role="alert" class="warning" id="inputError" hidden></p>
  </div>
  <article id="resultPane">
   <div id="emptyResult" hidden>{t("Check the inputs before using these results.", "先检查输入，再看结果。")}</div>
   <div id="results">
    <h3 id="finding" aria-live="polite"></h3>
    <div class="tiles">
     {tile("total", t("Total change", "总量变化"))}
     {tile("active", t("Per account", "每账号"))}
     {tile("common", t("Per shared account", "每个共同账号"))}
     {tile("rate", t("Per unit", "每单位"))}
    </div>
    <div id="movement" class="bridge"></div>
    <p class="small" id="whatNext"></p>
    <details id="explain"><summary>{t("Separate count, intensity and unit amount", "把账号数、频率和单位消耗分开")}</summary>
    <div class="bridge" id="pieces"></div>
    <p class="small">{t("First change account count, then units per account, then amount per unit. Other update orders allocate interactions differently. Totals are calculated before rounding.", "依次替换账号数、每账号单位数、每单位消耗。换顺序会改变交互影响的分配。合计在显示舍入前计算。")}</p></details>
   </div>
  </article>
 </div>
 <div class="panel budget">
  <div><h3>{t("What would fit next week?", "下周的额度够用吗？")}</h3><p id="budgetInfo" class="small"></p></div>
  <div class="target">{numeric("future", t("Planned accounts", "预计账号数"))}{numeric("limit", t("Weekly budget", "一周额度"))}</div>
  <div class="answers"><p id="space" aria-live="polite"></p><p id="budgetError" class="warning" hidden></p><button type="button" id="print" class="action">{t("Print one page", "打印复核单")} ↗</button></div>
 </div>
 <p class="small">{t("A budget check assumes week two's unit amount. Mix, task quality, account activity and entitlements can change. Blank budget fields use week two. Keep the same monetary unit throughout.", "预算试算固定第二周的每单位消耗。调用组合、任务质量、账号活跃度和权益都会变。预算处留空沿用第二周。金额模式下各处币种需一致。")}</p>
</section>
<section id="how">
 {flag("04", t("Evidence & limits", "证据和边界"))}
 <h2>{t("What the logs can tell us", "这些记录能说明什么")}</h2>
 <div class="endCols">
  <div><h3>{t("The public replay", "公开回放")}</h3>
  <p>{link(TRACE, "FreeInference")} · {t("1,186,253 eligible outer requests, 267 account labels and 16 weeks. A label may represent more than one person. Sessions can split at week boundaries. No model switch, measured invoice or quality rating.", "16 周共 1,186,253 次合格外层调用、267 个账号标识。一个标识不一定只代表一个人。会话可能在周界拆开。这是固定长度回放，没有实际切换、账单或质量标签。")}</p>
  <p>{t("Beijing list prices checked 14 Dec 2026. R is qwen3.7-plus and A is qwen-plus-2025-12-01. Apply one schedule to both weeks. No discounts or cache. Source cache metadata describes other traffic.", "固定北京地域 2026 年 12 月 14 日核读的非思考实时价。R 为 qwen3.7-plus，A 为 qwen-plus-2025-12-01。两周套同一价表，均不计折扣和缓存。原记录的缓存字段属于原始工作负载。")}</p>
  <p>{link(PRICE, t("Prices", "单价"))} · {link(back + "study/weeks.csv", t("Download weekly totals", "下载逐周汇总"))} · {link(back + "study/weeks.json", t("Paired results", "配对结果"))}</p></div>
  <div><h3>{t("Check the denominator", "先核分母")}</h3>
  <p>{t("The first comparison is raw direction. The 1% and 5% filters were added after seeing results. Excluding the highest-spend account in each week leaves three of 15 opposing directions at R and no cutoff. The same account need not be removed twice.", "主比较只看方向。1% 和 5% 门槛是事后增加的。每周剔除模拟费用最高的账号后，R 价表零门槛还剩 3 对反向。两次剔除的账号可能不同。")}</p>
  <p>{t("Membership changes can move an average. An account missing in one window may just be inactive or unreported. More calls may reflect more work or more retries. Check accepted tasks separately.", "账号构成变了，均值也会变。一周未出现可能只是未使用或没记录。请求变多可能因为完成更多工作，也可能因为重试。合格产出要另行核对。")}</p>
  <p>{link(AIR, t("Airbnb and AWS case", "Airbnb 团队案例"))} · {link(DOCS, t("Copilot fields", "Copilot 字段"))} · {link(route + "#pilot", t("Check acceptance", "验收成本"))}</p></div>
 </div>
 <div class="links"><a class="action" href="{how}">{t("Method and code", "方法与代码")} ↗</a><a class="under" href="{route}">{t("Check the price change", "复核切换价表的影响")}</a></div>
</section>
</main>
<footer><div class="wrap">{t("Weekly figures adapted from", "逐周数字重新汇总自")} {link(TRACE, "FreeInference")} · William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi &amp; Juncheng Yang (2026) · {link("https://creativecommons.org/licenses/by/4.0/", "CC BY 4.0")} · {t("Independent analysis", "独立试算")}</div></footer>
<div id="sheet"></div>
<script>{script}</script>
</body>
</html>
"""


def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--check", action="store_true")
    args = arg.parse_args()
    for zh, k in [(False, "index.html"), (True, "zh/index.html")]:
        f = HERE / k
        data = page(zh).encode("utf8")
        if args.check and (not f.is_file() or f.read_bytes() != data):
            raise SystemExit("Rebuild " + k)
        if not args.check:
            f.write_bytes(data)
    print("Two pages verified." if args.check else "Two pages built.")


if __name__ == "__main__":
    main()
