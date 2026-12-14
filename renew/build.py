"""Build standalone bilingual pages. Requires Python 3.11+ only."""

from pathlib import Path
import argparse
import base64
import hashlib
import html

ROOT = Path(__file__).resolve().parent
BASE = "https://tryu-ai.github.io/same-total/renew/"
CODE = "https://github.com/tryu-ai/same-total/tree/main/renew"


def read(name):
    return (ROOT / "src" / name).read_text(encoding="utf-8").strip()


def build(zh):
    def t(a, b):
        return b if zh else a

    lang = t("en", "zh-CN")
    path = t("", "zh/")
    url = BASE + path
    local = t("../", "../../")
    title = t(
        "Same Total · Check a commission, then a renewal",
        "Same Total · 分成账单对吗？还值得续费吗？",
    )
    desc = t(
        "Two mistakes can cancel out. Check a fee export, calculate the sales you need to break even, and read a holdout without uploading any orders.",
        "分成合计对得上，逐单可能还有差。核收费，算回本线，检查随机留出组。数据留在浏览器。",
    )
    script = "\n".join(read(k) for k in ("math.js", "fees.js", "ui.js"))
    if "</script" in script.lower():
        raise ValueError("closing tag in script")
    csp = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()

    def inp(key, a, b, value, suffix="", integer=False):
        label = t(a, b)
        return f'<label class="field" for="{key}"><span>{label}</span><span class="input"><input id="{key}" type="text" inputmode="{"numeric" if integer else "decimal"}" autocomplete="off" autocorrect="off" spellcheck="false" value="{value}">{f"<b>{suffix}</b>" if suffix else ""}</span></label>'

    def check(key, a, b):
        return f'<label class="tick"><input id="{key}" type="checkbox" checked><span>{t(a, b)}</span></label>'

    def seat(name, a, b):
        return f'<article class="receipt" aria-live="polite" aria-atomic="true" id="r-{name}" aria-label="{t(a, b)}"></article>'

    def section(key, num, a, b, c, d):
        return f'<section class="pane" id="p-{key}" aria-labelledby="h-{key}" hidden><div class="deck"><div><p class="micro">{num} / 03</p><h2 tabindex="-1" id="h-{key}">{t(a, b)}</h2><p class="intro">{t(c, d)}</p></div><button class="reset ghost" data-kind="{key}">{t("Reset example", "恢复示例")}</button></div><div class="work">'

    def head(k, a, b):
        return f'<div class="tools"><h3>{t(a, b)}</h3><span class="tag" id="state-{k}">{t("Example", "示例")}</span></div>'

    def error(k):
        return f'<p class="error" hidden id="err-{k}" role="alert"></p>'

    def line(k, a, b):
        return f'<a href="#{k}" data-link="{k}">{t(a, b)}</a>'

    def arm(prefix, a, b, total, sd):
        return f"""<fieldset><legend>{t(a, b)}</legend><div class="grid trio">
          {inp(prefix + "n", "Assigned", "分配人数", "20000", integer=True)}
          {inp(prefix + "s", "Total contribution", "净贡献合计", total)}
          {inp(prefix + "d", "Sample SD", "样本标准差", sd)}
        </div></fieldset>"""

    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'none'; script-src 'sha256-{csp}'; style-src 'unsafe-inline'; object-src 'none'; form-action 'none'; base-uri 'none'; img-src data:">
<meta name="referrer" content="no-referrer">
<meta name="description" content="{html.escape(desc, quote=True)}">
<title>{title}</title>
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{BASE}">
<link rel="alternate" hreflang="zh-CN" href="{BASE}zh/">
<meta name="theme-color" content="#f6f5f0">
<meta property="og:title" content="{title}">
<meta property="og:type" content="website">
<meta property="og:description" content="{html.escape(desc, quote=True)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}preview{t("", "-zh")}.png">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%232244ad'/%3E%3Cpath d='M6 11h20M6 21h20M21 5L11 27' fill='none' stroke='white' stroke-width='3'/%3E%3C/svg%3E">
<style>{read("style.css")}</style>
</head>
<body>
<a class="skip" href="#main">{t("Skip to workspace", "跳到工具")}</a>
<header><div class="wrap top">
<a class="brand" href="{local}index.html#{t("en", "zh")}"><b>≠</b>Same Total</a>
<span class="trail">{t("Sales fees", "销售分成")}</span>
<a class="lang" id="lang" href="{t("zh/index.html", "../index.html")}" hreflang="{t("zh", "en")}" lang="{t("zh", "en")}">{t("中文", "English")}</a>
<a class="source" href="{CODE}">GitHub ↗</a>
</div></header>
<main id="main" class="wrap">
<div class="mast"><div><h1>{t("Before you renew", "续费前，先对账")}</h1>
<p>{t("How much did you pay per order? How many sales had to be new?", "逐笔看分成收得对不对，再算有多少生意必须是新增的。")}</p></div>
<div class="priv"><i aria-hidden="true"></i>{t("Local only · no uploads", "仅在本页计算 · 不上传")}</div></div>
<div class="live">
<nav aria-label="{t("Worksheets", "复核表")}">
{line("fees", "01　Check fees", "01　核对分成")}
{line("bill", "02　Break even", "02　算回本线")}
{line("split", "03　Use a holdout", "03　看随机对照")}
</nav>
{section("fees", "01", "Do the rows agree?", "合计相同，逐笔也对吗？", "Try four orders. Switch to fees after refunds and check which rows move.", "先看这四笔订单。把计费口径改为退款后，观察差异出在哪几笔。")}
<div class="pad">
{head("fees", "Fee rule", "计费规则")}
<div class="choice">
<label><input type="radio" name="basis" id="pre" value="gross" checked><span>{t("Before refunds", "退款前")}</span></label>
<label><input type="radio" name="basis" id="post" value="net"><span>{t("After refunds", "退款后")}</span></label></div>
<div class="grid">
{inp("rate", "Commission (%)", "分成比例（%）", "3.5", "%")}
{inp("cap", "Cap per order · 0 for none", "每笔封顶，0 为不限", "0")}
</div>
<label for="orders" class="sheetlabel">{t("Orders · numbers only, no header", "逐单金额 · 只贴数字，不加表头")}</label>
<p class="colnames" id="columns">{t("Sale before refunds, refund, billed fee", "退款前销售额，退款额，实收分成")}</p>
<textarea spellcheck="false" autocorrect="off" autocomplete="off" id="orders" aria-describedby="columns rowhint" rows="5" maxlength="1000001">2500,1000,87.50
1500,0,62.50
3000,0,95
3000,0,105</textarea>
<p class="hint" id="rowhint">{t("One eligible order per line. Use commas or tabs. Strip names, IDs and currency signs. No thousands separators.", "每行一笔符合计费条件的订单。用英文逗号或制表符分隔。去掉姓名、单号、货币符号和千位分隔符。")}</p>
{error("fees")}
<div class="action"><button class="primary" id="use">{t("Use billed totals →", "带入实收金额 →")}</button>
<button class="ghost" id="export">{t("Save differences", "导出差异 CSV")}</button></div>
</div>
{seat("fees", "Commission result", "分成复核结果")}
</div>
<div id="rows"></div>
<details><summary>{t("When does this formula apply?", "什么样的账单可以查？")}</summary>
<p>{t("Use one settled currency and period. Eligibility, tax treatment and attribution must already be checked. Per order, multiply the eligible sale by the percentage, round half up to cents, then apply the cap. Check differences against the agreement before disputing a charge.", "仅适合同一账期、同一币种的已结订单。先核实归因、计税和计费资格。每单按选定销售额乘比例，四舍五入到分再封顶。差异需要结合合同复核。")}</p>
<p>{t("Skip tiers, credits, free allowances, monthly rounding, negative fees, or split payments. Refunds must belong to the same orders. Check for missing or duplicate rows upstream. Up to 20,000 rows, one million characters and one billion per column or calculated total.", "不适用阶梯、抵扣、免佣额度、整月取整、负分成或拆付。退款要属于同一订单，需先在本地查重和补漏。最多 2 万行、100 万字符，各列和计算合计不超过 10 亿。")}</p>
</details></section>

{section("bill", "02", "What must be new?", "多少销售额必须是新增的？", "Only attributed orders on hand? Find the break-even point without claiming a lift.", "只有归因订单时，可以反推回本条件。实际新增了多少，还要看对照。")}
<div class="pad">
{head("bill", "One comparable period", "同一周期，统一币种")}
<p id="from-fees" hidden>{t("Copied the sales, refunds and billed commission once. Enter your own assumptions for custom orders. Later edits do not sync.", "只复制本次的销售额、退款和实收分成。改用自己的账单时，需另填其他数字。后续更改不会自动同步。")}</p>
<div class="grid">
{inp("gross", "Attributed sales", "归因销售额，退款前", "10000")}
{inp("refunds", "Matched refunds", "对应退款", "1000")}
{inp("variable", "Billed commission", "实收分成", "350")}
{inp("fixed", "Subscription", "订阅费", "250")}
{inp("ops", "Other extra costs", "额外人力等成本", "0")}
{inp("margin", "Margin before fees (%)", "付费前贡献率（%）", "25", "%")}
</div>
<p class="hint">{t("Margin on incremental net sales after goods and variable fulfillment costs. Include discounts once. Exclude the three costs entered here.", "贡献率按新增净销售额计算，先扣货品与随销量变化的履约成本。折扣只扣一次，分成、订阅费、额外人力不重复扣。")}</p>
<div class="rule"></div>
{inp("share", "Suppose this % was new", "假定其中这部分是新增（%）", "20", "%")}
<div class="chips" id="shares"><button data-number="0">0%</button><button data-number="20">20%</button><button data-number="40">40%</button><button data-number="100">100%</button></div>
{error("bill")}
</div>
{seat("bill", "Break-even result", "回本结果")}
</div>
<details><summary>{t("How to read the threshold", "怎么算这条线？")}</summary>
<p>{t("Divide total avoidable costs by the contribution margin and then by retained attributed sales. A minimum is rounded up. A fee ceiling is rounded down. The percentage is a scenario, never a measurement of lift.", "把需覆盖的三项费用相加，除以贡献率，得到所需新增销售额。再除以扣退款后的归因销售额，得到回本比例。最低要求向上取整，可承受金额向下取整。输入的新增占比是假设。")}</p>
<p>{t("Assume constant margin and billed costs at this volume. No substitution, support savings or sales outside attributed orders. If these matter, measure outcomes for everyone assigned in a randomized comparison. Use forward costs for renewal, leaving out sunk costs.", "假设在这批销量下费额和贡献率不变，暂不计商品替代、节省客服工时和归因以外的影响。若这些很重要，需统计所有随机分配对象的结果。续费时只算还能避免的支出，已经付掉且不能收回的成本不计。")}</p>
</details></section>
{section("split", "03", "Does the gain cover the fee?", "新增贡献够付固定费吗？", "Compare two randomized groups. Include customers who never visited, chatted or bought.", "比较两组独立随机分配的顾客。没访问、没聊天或没购买的人都留下。")}
<div class="pad">
{head("split", "One result per assigned unit", "每名分配对象一个结果")}
<div class="chips variants"><button id="loud">{t("Wide spread", "示例 · 波动大")}</button><button id="quiet">{t("Same totals, less spread", "相同合计 · 波动小")}</button></div>
<p class="hint">{t("Net contribution = retained sales minus variable costs and per-order fees. Include every assigned unit. Exclude the fixed fee. Sample SD uses n − 1.", "净贡献为退款后销售额扣去随量成本和逐笔分成。每人一项，未购买也计入。固定费另填。样本标准差使用 n − 1 作分母。")}</p>
{arm("t", "Service on", "启用组", "21300", "3.40")}
{arm("c", "Holdout", "对照组", "20000", "3.30")}
<div class="grid trio">
{inp("plan", "Planned on (%)", "计划启用占比（%）", "50", "%")}
{inp("future", "Next period units", "下期计划人数", "20000", integer=True)}
{inp("extra", "New fixed costs", "下期新增固定费", "600")}
</div>
<fieldset class="checks"><legend>{t("Check these before using your numbers", "换用自己数字时，请逐项核实")}</legend>
{check("assignment", "Random assignment, independent units and no interference", "确实随机、对象独立、分组之间不互相影响")}
{check("complete", "All assignments present, same window and settled refunds", "全量分配记录，观察期相同，退款已结清")}
{check("costs", "Variable costs complete, fixed costs entered only once", "随量成本完整，固定成本只扣一次")}
{check("stable", "One planned comparison, no peeking, sufficient events, stable mix and no dominant outliers", "预先指定一次比较，无中途择时，事件充足、客群稳定、极端值不主导结果")}
</fieldset>
{error("split")}
</div>
{seat("split", "Randomized comparison", "随机对照复核结果")}
</div>
<details><summary>{t("Formula, sample checks and limits", "计算、样本检查与局限")}</summary>
<p>{t("Estimate = (mean with service − holdout mean) × planned units − incremental fixed costs. The approximate 95% interval adds and subtracts 1.96 × planned units × √(SD₁²/n₁ + SD₀²/n₀). It covers sampling uncertainty in the mean under these assumptions, not the range of future cash outcomes.", "点估计为两组人均净贡献之差乘下期计划人数，再减新增固定成本。大样本近似 95% 区间在点估计两侧加减约 1.96 × 计划人数 × √(SD₁²/n₁ + SD₀²/n₀)。它描述假设成立时均值的抽样不确定性，不能预测下一期现金波动。")}</p>
<p>{t("The page withholds a projection if a check is missing, either observed or expected arm is under 500, an SD is zero, or the 1 df ratio check yields χ² ≥ 10.828. The size threshold is a screen. It cannot rule out sparse purchases, selective exclusions or heavy tails.", "缺任一确认、任一组实际或计划期望人数小于 500、标准差为零或分配比例检查 χ² ≥ 10.828（1 个自由度）时，不给下期推算。人数限制只是初筛，无法排除购买太少、选择性漏报或极端值。")}</p>
<p>{t("For clusters, repeated checks, several offers, changing allocation or rare outcomes, stop and redesign the analysis. Never rebalance by deleting rows. The optional Python utility prepares the six group inputs locally.", "按门店分组、反复查看结果、多方案筛选、分流比例变化或事件稀少时，应另行设计分析。不要靠删数据配平。可用本地 Python 工具生成六个分组数字。")} <a href="{CODE.replace("/tree/", "/blob/")}/{"README.zh.md" if zh else "README.md"}">{t("Local workflow", "本地流程")} ↗</a></p>
</details></section>
<button hidden id="back" class="float"></button>
<div class="actions"><button id="print">{t("Print this review", "打印当前复核单")}</button><button class="ghost" id="wipe">{t("Clear all inputs", "清空全部输入")}</button>
<p>{t("No account or tracking. When switching language, inputs reset. Keep reports private.", "无需账号，无跟踪。切换语言会重置数字。请妥善保管导出的内容。")}</p></div>
</div>
<noscript>
<h2>{t("Try this example on paper", "用纸笔试一例")}</h2>
<p>{t("Enable JavaScript to work with your own numbers.", "启用脚本后可改数复算。")}</p>
</noscript>
<aside class="story" id="example">
<h2>{t("Why two totals can agree", "合计相同，为什么仍有差异？")}</h2>
<p>{t("Four invented sales of 2,500, 1,500, 3,000 and 3,000 were billed 87.50, 62.50, 95 and 105. At 3.5% the total matches 350. On line two the charge is 10 higher than the formula. On line three it is 10 lower. Refund 1,000 on line one and use a post-refund rule. The formula now gives 315.", "四笔虚构销售额为 2,500、1,500、3,000 和 3,000。实收分成为 87.50、62.50、95 和 105。按 3.5% 收取，合计都是 350。第二笔比公式多 10，第三笔少 10。第一笔退了 1,000，若约定在退款后计费，应收合计降到 315。")}</p>
<p>{t("With 9,000 retained, 350 billed and a subscription of 250, a 25% margin requires at least 2,400 in new sales. Counting 20% as new leaves −150. Counting 40% leaves +300. The invoice cannot tell us which happened.", "留下 9,000 销售额，实收分成 350，另付 250 订阅费。按 25% 贡献率，至少要有 2,400 属于新增。若新增占 20%，则差 150。换成 40%，则余 300。这张账单本身无法告诉我们实际新增了多少。")}</p>
<h2>{t("What changed in a 64,000-customer experiment?", "一场 64,000 人的实验，为什么换个分母就改了选择？")}</h2>
<p>{t("In a 2008 randomized email test, the women’s merchandise email had higher spend per buyer. The men’s merchandise email had greater incremental spend per assigned customer. Buying came after assignment. Keep every assigned customer in the comparison, including non-buyers.", "在 2008 年的随机邮件实验里，女装邮件的购买者客单价更高，男装邮件按全体分配人数算的平均增收更高。购买发生在分组之后。比较时保留没购买的顾客，才不会漏掉邮件改变谁来下单的影响。")}</p>
<p>{t("Neither the cost assumptions above nor the demo numbers come from that study. The historical result does not establish the effect of a sales agent today.", "上面的示例账单和费用均为虚构。历史实验不能说明今天的 AI 导购能赚多少钱。")} <a href="https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0">{t("Original study", "原题")} ↗</a> · <a href="{CODE.replace("/tree/", "/blob/")}/{"README.zh.md" if zh else "README.md"}">{t("Methods and data checks", "复算方法")} ↗</a></p>
</aside>
</main>
<footer class="wrap">Same Total · tryu-ai　<a href="{CODE}">{t("Source and limitations", "源码与适用边界")} ↗</a><span>{t("For exploration. Verify the agreement and data before acting.", "用于探索。实际结算请复核约定和原始记录。")}</span></footer>
<script>{script}</script>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for zh in (False, True):
        path = ROOT / ("zh/" if zh else "") / "index.html"
        s = build(zh)
        if args.check:
            if not path.is_file() or path.read_bytes() != s.encode():
                raise SystemExit(f"Stale {path.name}")
        else:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(s, encoding="utf-8", newline="\n")
        print("Verified" if args.check else "Built", path.relative_to(ROOT))


if __name__ == "__main__":
    main()
