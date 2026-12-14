"""Build offline English and Chinese pages from published aggregate results."""

from base64 import b64encode
from hashlib import sha256
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = "https://tryu-ai.github.io/same-total/tokens/cache/"
SOURCE = "https://github.com/tryu-ai/same-total/blob/main/tokens/cache/"
GUIDE = "https://ai.google.dev/gemini-api/docs/caching"
PRICE = "https://ai.google.dev/gemini-api/docs/pricing"
NOTE = "https://ai.google.dev/gemini-api/docs/changelog"
FREE = "https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1"
QWEN = "https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912"


def read(path):
    return (HERE / path).read_text(encoding="utf8").strip()


def effect(x):
    return 100 * (x["wait_cost20"] - x["default_cost20"]) / x["default_cost20"]


def results():
    data = json.loads(read("study/results.json"))
    second = json.loads(read("study/transfer.json"))
    out = {}
    for key in ["agent", "traceA", "coder", "thinking", "traceB"]:
        records = (
            data["settings"]
            if key == "agent"
            else {k: v for k, v in second[key].items() if k != "info"}
        )
        out[key] = {}
        for name, row in records.items():
            n = row["sessions"] if key == "agent" else row["scopes"]
            win, tie, lose = [
                row.get("wait_vs_default_" + s, 0) for s in ("less", "same", "more")
            ]
            assert win + tie + lose == n
            out[key][name] = dict(
                requests=row["requests"],
                units=n,
                win=win,
                tie=tie,
                lose=lose,
                defaultR=row["default_r"],
                defaultW=row["default_w"],
                waitR=row["wait_r"],
                waitW=row["wait_w"],
                **{m: row[m + "_cost20"] for m in ("cold", "default", "wait", "last")},
            )
    assert len(data["week"]) == 16 and all(effect(v) > 0 for v in data["week"].values())
    assert sum(second[k]["info"]["rows"] for k in second) == 269681
    return out, data


def render(zh):
    def t(en, cn):
        return cn if zh else en

    lang = t("en", "zh-CN")
    page = SITE + t("", "zh/")
    doc = SOURCE + t("README.md", "README.zh.md")
    values, agg = results()
    label = t("Cache writes", "缓存写入")
    title = t(
        "Both read 25% from cache. Should both write?", "同样命中 25%，都该写缓存吗？"
    )
    desc = t(
        "Two workloads with the same usage counters make opposite decisions. Explore new Gemini 4 input charges, replay public prefixes, and check two numeric columns offline.",
        "同样的输入、命中和写入数，哪边值得付费写入？拖动一个数字，用公开序列复算，再在本机比较你自己的两列用量。",
    )
    csv = {
        k: read(f"examples/{k}.csv") + "\n"
        for k in ("twins", "cold-off", "warm-off", "mixed")
    }
    rows = ""
    for k, v in agg["week"].items():
        rows += f'<tr><th scope="row">{k[:10]}</th><td>{v["requests"]:,}</td><td>{effect(v):+.2f}%</td></tr>'

    def ref(url, en, cn):
        return f'<a href="{url}">{t(en, cn)}</a>'

    def tag(names):
        return "".join(
            f'<button data-dataset="{k}">{t(e, c)}</button>' for k, e, c in names
        )

    menu = tag(
        [
            ("agent", "Agent sessions", "智能体"),
            ("traceA", "Chat", "聊天"),
            ("coder", "Coding", "编程"),
            ("thinking", "Reasoning", "推理"),
            ("traceB", "API", "API"),
        ]
    )
    js = "\n".join(
        [
            "'use strict';",
            read("src/model.js"),
            "const ZH=" + json.dumps(zh) + ";",
            "const STUDY=" + json.dumps(values, separators=(",", ":")) + ";",
            "const EXAMPLES=" + json.dumps(csv, separators=(",", ":")) + ";",
            read("src/ui.js"),
        ]
    )
    assert "</script" not in js.lower()
    digest = b64encode(sha256(js.encode()).digest()).decode()
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{digest}'; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>{title} · Gemini 4</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{page}">
<link rel="alternate" hreflang="en" href="{SITE}"><link rel="alternate" hreflang="zh-CN" href="{SITE}zh/">
<link rel="icon" href="data:,">
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">
<meta property="og:url" content="{page}"><meta property="og:image" content="{SITE}preview{t("", "-zh")}.png"><meta name="twitter:card" content="summary_large_image">
<style>{read("src/style.css")}</style></head>
<body><header class="wrap top"><span class="brand"><svg width="30" height="26" viewBox="0 0 30 26" aria-hidden="true"><path d="M1 4h28M1 13h20M1 22h12" stroke="#0c6262" stroke-width="6"/></svg>{label}</span>
<nav>{ref("#study", "Replay", "公开回放")}{ref("#check", "Try my data", "本地试算")}{ref(doc, "GitHub", "GitHub")}<a id="swap" hreflang="{t("zh-CN", "en")}" href="{t("zh/index.html", "../index.html")}">{t("中文", "EN")}</a></nav></header>
<main class="wrap">
<noscript>{t("The tables below work without JavaScript. Enable it for interactive estimates.", "下方逐周表可直接查看。交互试算需要启用 JavaScript。")}</noscript>
<section id="twins">
<div class="pair headline"><p class="kicker">GEMINI 4　/　{t("INPUT COST", "输入成本")}</p>
{ref("#rules", "Jan 12, 2027 · scheduled rules ↘", "2027 年 1 月 12 日 · 预告规则 ↘")}</div>
<h1>{title}</h1>
<p class="dek">{t("Switch off new writes. The service can still read an existing prefix. Which reads would survive?", "关闭新写入后，已有的缓存依然能读。两组任务的差别，就在还能读到多少。")}</p>
<div class="fixture">
<div class="spec row"><strong>{t("Two calls, 16,384 input tokens each", "两次请求，各输入 16,384 个 token")}</strong><span>{t("Constructed example · input only", "构造示例 · 只算输入")}</span></div>
<div class="strips" role="img" aria-label="{t("First request writes all 16,384 tokens. Second reads 8,192 and writes 8,192. Both scenarios share these counters.", "开写入时，首次写入 16,384，第二次读取 8,192，写入 8,192。两种情况的这些计数相同。")}">
<div><span>{t("First", "第一次")}</span><div class="strip"><span>{t("Write", "写入")} 16,384</span></div></div>
<div><span>{t("Next", "第二次")}</span><div class="strip"><span class="read">{t("Read", "读取")} 8,192</span><span>{t("Write", "写入")} 8,192</span></div></div>
</div>
<div class="cards">
<div><div class="scenario"><span class="letter">A</span><h2>{t("We warmed it", "第一次写入才有命中")}</h2></div>
<p>{t("With writes off, no reads remain. The second call needed the first write.", "两次请求共用开头。关掉写入，第二次能读到的数量降到零。")}</p>
<div class="out"><span>{t("On saves", "开写入省")}</span><strong id="coldValue">5.00%</strong></div>
<button id="cold">{t("See the math", "看这一笔")} ↘</button></div>
<div><div class="scenario"><span class="letter">B</span><h2>{t("Already warm", "命中来自别处")}</h2></div>
<p>{t("A separate call in this project already supplied the second prefix. All reads remain.", "第二次请求的开头已由同项目的其他调用写入。关掉这两次写入，仍能读到 8,192 个。")}</p>
<div class="out"><span>{t("On costs more", "开写入贵")}</span><strong id="warmValue">24.59%</strong></div>
<button id="warm">{t("See the math", "看这一笔")} ↘</button></div>
</div></div>
<p class="note" id="footnote">{t("On compared with off for the same two calls. Assume every eligible unread token is written. No Gemini traffic was generated.", "按同一组两次请求开写入相对关闭的差异，假定能写的未命中部分全部写入。没有向 Gemini 发请求。")}</p>
</section>
<section id="ruler">
<div class="kicker">01　/　{t("BREAK-EVEN", "保本线")}</div>
<div class="grid">
<div><h2>{t("How many extra reads pay for a write?", "额外读到多少才值得写？")}</h2>
<p>{t("A write costs an extra 0.25 of the base rate. Each additional read saves 0.95. Compare only reads that depend on these writes.", "每写一个 token 多付原价的 0.25，每多读到一个省 0.95。先扣掉关写入后还能命中的部分。")}</p>
<p class="formula">{t("Write 19 tokens. Recover the premium with 5 additional reads. Save with 6.", "写 19 个，额外读 5 个保本。多读到第 6 个才省钱。")}</p>
<p id="threshold"></p>
<p class="note">{t("These are token counts, not request counts. The line moves with the write volume. A real prefix may only change in blocks.", "这里按 token 计，不按请求数计。写入量变了，分界也会变。真实前缀可能按块变化。")}</p></div>
<div class="meter">
<div class="pair"><label for="survive">{t("Reads left with writes off", "关闭后仍命中的 token")}</label><strong id="count"></strong></div>
<input type="range" id="survive" value="0" min="0" max="8192" step="1">
<div class="pair"><span>A　0</span><span>8,192　B</span></div>
<div class="row snaps"><button data-stay="0">A</button><button data-stay="1724">1,724</button><button data-stay="1725">1,725</button><button data-stay="8192">B</button></div>
<p id="result" role="status"></p>
<div class="pair"><span>{t("Writes on", "开启写入")}</span><strong id="onBill"></strong></div>
<div class="pair"><span>{t("Writes off", "关闭写入")}</span><strong id="offBill"></strong></div>
<p class="note">{t("Illustration per 10,000 identical pairs, USD at Carbon Standard. The slider changes counterfactual read counts. It makes no prediction.", "按 1 万对相同请求、Carbon Standard 输入价折算美元。滑块只改对照情景下的读取量，不能预测命中。")}</p>
</div></div></section>
<section id="study">
<div class="kicker">02　/　{t("HISTORICAL REPLAY", "公开负载回放")}</div>
<h2>{t("What if you wait for a repeat?", "等前缀重复一次再写呢？")}</h2>
<p class="dek">{t("We replayed public request sequences under proposed prices. Waiting avoided some writes but also sacrificed future reads. Change the workload to see which mattered more.", "把预告的相对价格套到两套公开序列。等一次能少写，也会错过后面的读取折扣。切换工作量，看看哪一项更贵。")}</p>
<div class="row tabs" id="sets" role="group" aria-label="{t("Trace", "样本")}">{menu}</div>
<div class="studybox">
<div class="pair"><div><h3 id="traceTitle"></h3><p class="note" id="size"></p></div>
<label class="pick"><span>{t("Replay setting", "回放假设")}</span><select id="assumption"></select></label></div>
<div class="comparison">
<div class="deltaBox"><p>{t("Wait vs default · input only", "等一次相对默认写入 · 仅输入")}</p><strong id="change" role="status"></strong><p id="why"></p></div>
<div class="bars"><p>{t("No sharing, no writes = 100", "不共享且不写入的输入成本设为 100")}</p>
{"".join(f'<div class="bar"><span>{name}</span><div><b id="{metric}Bar"></b></div><strong id="{metric}Val"></strong></div>' for metric, name in [("cold", t("Cold", "全冷")), ("default", t("Default", "默认")), ("wait", t("Wait", "等一次")), ("last", t("Known last", "已知末次"))])}
</div></div>
<p id="units"></p><p class="note" id="note"></p>
</div>
<p>{t("The timing and sharing boundary can reverse a result. In the coding trace, waiting saves 6.91% within parent trees. Pooling unrelated trees in an artificial common namespace makes it 3.99% more expensive.", "共享范围可能反转结论。编程序列只在同一请求树内共享，等一次省 6.91%。假定整份样本在一个虚构的公共空间共享，等一次反而贵 3.99%。")}</p>
<button id="flip">{t("Switch coding scope", "切换编程样本的共享范围")} ⇄</button>
<details><summary>{t("All 16 agent weeks and replay assumptions", "查看智能体的 16 周结果与全部回放假设")}</summary>
<div class="grid">
<div><p>{t("FreeInference. Only outer requests within each session, model and provider. Full 16-token blocks in o200k_base. No single-request sessions. All 16 weeks showed higher input cost when waiting, but this workload is unusually repetitive.", "FreeInference 仅取外层请求，限同一会话、模型和提供方。按 o200k_base 每 16 个 token 一块，舍去不满一块的末尾。样本没有单请求会话，重复率很高。16 周等待策略的模拟输入费都更高。")}</p>
<p>{t("Qwen-Bailian. Four short traces, 269,681 requests. Primary setting uses connected parent trees and an assumed five-second delay to completion. Rows can lack follow-ups at a window edge. The isolated API roots have no possible tree-level reuse. Artificial pooling cannot establish permission or real-world feasibility.", "百炼四个短窗口共 269,681 条，按父子请求相连的树划分，默认假定到达五秒后可用。窗口边缘可能看不到后续请求。API 样本在树内没有复用机会。虚构合池不能证明跨树共享可行或获准。")}</p>
<p>{t("Strictly earlier completion, five-minute lookback, 4,096-token prefix minimum, ideal retention within the window. Default writes every eligible suffix. Wait first requires an earlier matching request in the window. Known last skips only each route’s final write and needs advance knowledge. Read hits refresh. Cold starts empty and never writes.", "主设置只看严格早于本次开始、完成不超过五分钟的请求。共同前缀至少 4,096 个 token，窗口内按理想留存。默认写入全部合格未命中后缀，等待策略须先见一次匹配。已知末次只跳过每条路线最后的写入，需要事先知道结束点。读取可刷新，全冷始终不写。")}</p>
<p>{t("Different models, tokenization, admission and eviction. No observed Gemini bills. The main rules were locally hashed before replay. The second data source was added after seeing the first results.", "原模型、分词和缓存实现都不同。没有观察 Gemini 账单。主方案在回放前本机留存校验值，第二批样本是看过主结果后增补的。")}</p></div>
<table><caption>FreeInference · {t("Main setting", "主设置")}</caption><thead><tr><th scope="col">{t("Week of", "周起日")}</th><th scope="col">{t("Requests", "请求")}</th><th scope="col">{t("Wait vs default", "等待相对默认")}</th></tr></thead><tbody>{rows}</tbody></table>
</div></details>
</section>

<section id="check">
<div class="kicker">03　/　{t("LOCAL CHECK", "本机复核")}</div>
<h2>{t("Can your counts decide it?", "手头的数字，够做决定吗？")}</h2>
<p class="dek">{t("Start with just input and cached tokens. Unknown writes and reads with writes off can be left blank. You get a range before a recommendation.", "先给输入与读取量。写入量和关写入后的读取量不知道就留空，先看费用范围能不能排除一种选择。")}</p>
<div class="row tabs" id="sets2" role="group" aria-label="{t("Local examples", "本机示例")}">
<button data-try="unknown">{t("Only two columns", "只有两列")}</button>
<button data-try="cold">{t("A · no reads left", "A · 没有剩余读取")}</button>
<button data-try="warm">{t("B · all reads left", "B · 全部仍能读取")}</button>
<button data-try="other">{t("Mix of lengths", "混合长度")}</button>
<button data-try="more">{t("Off reads more", "关写入后读得更多")}</button>
</div>
<div class="grid checkgrid">
<div class="numbers">
<p id="sourceLabel"></p>
<label for="total">{t("Total input, including reads", "总输入，含命中")}</label><input id="total" type="text" maxlength="12" inputmode="numeric" autocomplete="off">
<label for="hit">{t("Reads with writes on", "开写入时的读取量")}</label><input id="hit" type="text" maxlength="12" inputmode="numeric" autocomplete="off">
<label for="cap">{t("Eligible unread ceiling, if known", "可写未命中量上限，选填")}</label><input id="cap" type="text" maxlength="12" inputmode="numeric" autocomplete="off" aria-describedby="capNote">
<p class="note" id="capNote">{t("If blank, all unread input sets the ceiling. Importing CSV excludes calls below 4,096.", "留空按所有未命中部分作上限。导入 CSV 会剔除输入未满 4,096 的请求所能产生的写入。")}</p>
<label for="write">{t("Written tokens, if known", "写入量，实测或假设，选填")}</label><input id="write" type="text" maxlength="12" inputmode="numeric" autocomplete="off">
<label for="off">{t("Reads with writes off, if known", "关写入后的读取量，选填")}</label><input id="off" type="text" maxlength="12" inputmode="numeric" autocomplete="off">
<label for="price">{t("Paid Standard USD / million input", "付费 Standard 每百万输入美元价")}</label>
<select id="price"><option value="4">Carbon　$4.00</option><option value="3">Neon　$3.00</option><option value="1.5">Hydrogen　$1.50</option></select>
</div>
<div class="estimate"><p class="kicker">{t("ON MINUS OFF", "开写入减去关闭")}</p>
<p id="error" role="alert" hidden></p>
<div id="estimate"><h3 id="verdict" aria-live="polite"></h3><p class="gap" id="span"></p>
<p id="reason"></p>
<dl>{"".join(f'<div><dt>{t(e, c)}</dt><dd id="{k}"></dd></div>' for k, e, c in [("a", "Writes on", "开启写入"), ("b", "Writes off", "关闭写入"), ("c", "Before premium, same on reads", "相同命中、无加价"), ("w", "Assumed write range", "写入假设"), ("s", "Off-read range", "关闭后读取假设")])}</dl>
<p id="step"></p><p class="note" id="guard"></p></div>
<div class="row"><button id="download">{t("Summary JSON", "下载汇总")}</button><button id="print">{t("Print", "打印")}</button><button id="reset">{t("Clear", "清除")}</button></div>
</div></div>
<div class="import">
<h3>{t("Use local CSVs", "从本机 CSV 读入")}</h3>
<p>{t("Use the exact header input,cached and unsigned integers. One row for every text call. Select an optional second file in the same order, for the same inputs, with writes disabled. Each input length must match. Check the actual tasks and settings separately.", "固定表头 input,cached。每个文本请求一行，填非负整数。第二份表可选，按第一份表的任务及顺序，填关写入后的结果。两边每行输入长度必须相同，内容和设置另行核验。")}</p>
<div class="filegrid">
<div><label for="onFile">{t("Writes on · required", "开启写入 · 必选")}</label><input id="onFile" type="file" accept=".csv,text/csv"></div>
<div><label for="offFile">{t("Writes off · optional", "关闭写入 · 可选")}</label><input id="offFile" type="file" accept=".csv,text/csv"></div>
<button id="load">{t("Read locally", "本机读取")}</button></div>
<p class="note" id="fileState" role="status"></p>
<p class="note">{t("UTF-8. No quotes or extra fields. Up to 4 MB and 200,000 rows per file. Never include prompts, IDs or keys. No automatic network requests after loading. Save the page first to work offline. The summary contains amounts and aggregate token counts.", "每份 UTF-8 文件最多 4 MB、20 万行，不含引号或多余字段。不要放提示词、标识或密钥。页面载入后不主动联网，可先保存再断网用。下载与打印只含汇总和假设，金额和用量请妥善保管。")}</p>
<div class="row samples"><span>{t("Sample files", "下载示例")}</span>
<button data-file="twins">{t("On", "开写入")}</button><button data-file="cold-off">A · OFF</button><button data-file="warm-off">B · OFF</button>
{ref(doc, "CLI and limits", "命令行与限制")}</div>
</div></section>
<section id="rules">
<div class="kicker">04　/　{t("WHAT THE SWITCH DOES", "规则与边界")}</div>
<h2>{t("A turn can read without writing", "当轮不写，仍能读取")}</h2>
<div class="grid"><div>
<p>{t("According to the Dec 11 announcement, Gemini 4 caching on the Gemini Developer API is set to change on Jan 12, 2027. Eligible automatic writes will be charged 1.25× base input. Reads remain 0.05×. Other input is 1×. Default minimum eligibility window after writing is five minutes.", "按 12 月 11 日公告，Gemini Developer API 的 Gemini 4 计划在 2027 年 1 月 12 日更新。合格的自动写入按基础输入价 1.25 倍，命中读取仍为 0.05 倍，其他输入按原价。写入后默认至少五分钟具备享受读取折扣的资格。")}</p>
<p>{t("Writes stay on by default. On the Interactions API the per-request opt-out is not inherited by follow-up turns. Conversation storage is a different setting. This opt-out can be sent ahead of the pricing change and takes effect when paid writes begin.", "默认开启。Interactions 的关闭写入参数需要逐次传递，后续轮次不继承。会话存储是另一项设置。参数可提前传入，待付费写入开始时生效。")}</p>
<code>cache_control={{"mode": "off"}}</code>
<p>{t("Exclude Batch for now. Earlier model generations, output fees, storage, taxes, discounts, credits, Vertex AI and subscription plans are outside this page.", "暂不适用于 Batch。页面不算早期型号、输出费、存储、税费、折扣、赠额、Vertex AI 和订阅套餐。")}</p>
<p>{ref(NOTE, "Release notes", "更新公告")} · {ref(GUIDE, "Caching guide", "缓存指南")} · {ref(PRICE, "Standard rates", "基础价目")}</p>
</div>
<div>
<p>{t("Keep total input and rates fixed. Let R be reads with writes on, S reads with writes off, and W new writes with writes on. In base-rate token equivalents the difference is", "固定总输入和服务层。R 是开启时的读取，S 是关闭后的读取，W 是开启时新增写入。按普通输入 token 折算，开启相对关闭的费用差为")}</p>
<p class="formula">0.25 × W − 0.95 × (R − S)</p>
<p>{t("If S is missing, the estimate ranges from zero to all observed reads surviving. A measured S can be higher. If W is missing, we use zero to the eligible ceiling. These are outer bounds, not all combinations can occur. A cached token count alone does not identify paid writes.", "若缺 S，先假定已有读取能保留零到全部。若实测 S 更高可以直接输入。缺 W 时从零算到可写上限。范围是宽松边界，有些组合无法实现。只知道读取量，无法确认付费写入量。")}</p>
<p>{t("A/B tests can warm each other. Use separate permitted scopes and check matched inputs, starting warmth, routing and completion times. Do not incur costs just to try this page.", "两轮实测可能互相预热。需要独立且获准的作用域，核对任务、初始缓存、路由及时间。这里不用为试算发起付费请求。")}</p>
<p>{ref(doc, "Methods, code and source licenses", "方法、程序和数据许可")}</p>
</div></div></section>
</main>
<footer><div class="wrap"><p>{t("Independent analysis · rates checked", "独立研究 · 价目核验")} 2026.12.14</p>
<p>{ref(FREE, "FreeInference", "FreeInference")} · Nixon, Tian, Zheng, Gunawi &amp; Yang (2026) · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · {t("new aggregate replay", "重新回放后汇总")}</p>
<p>{ref(QWEN, "Qwen-Bailian", "Qwen-Bailian")} · Apache 2.0 · {t("derived counts", "独立计算")}　/　{ref(t("../switch/index.html", "../../switch/zh/index.html"), "Deadlines", "按时交付")}　/　{ref(t("../index.html", "../../zh/index.html"), "Qwen migration", "千问迁移")}</p></div></footer>
<section id="paper" aria-label="{t("Print summary", "打印汇总")}" hidden></section>
<script>{js}</script>
</body></html>
"""


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--check", action="store_true")
    opt = cli.parse_args()
    for flag in [False, True]:
        filename = HERE / ("zh/index.html" if flag else "index.html")
        raw = render(flag).encode()
        if opt.check:
            if raw != filename.read_bytes():
                raise SystemExit("Run build.py first")
        else:
            filename.parent.mkdir(parents=True, exist_ok=True)
            filename.write_bytes(raw)
        print(filename.relative_to(HERE), len(raw))
