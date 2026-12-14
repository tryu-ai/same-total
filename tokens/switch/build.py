"""Build two standalone, offline-ready pages. No fetch or build dependencies."""

import argparse
from base64 import b64encode
import hashlib
import html
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = "https://tryu-ai.github.io/same-total/tokens/switch/"
REPO = "https://github.com/tryu-ai/same-total/tree/main/tokens/switch"
SOURCE = (
    "https://github.com/gnana70/gemini-4-carbon-sudoku-test/tree/"
    "2bcf78f8a0d7dab5d4dc1fffb2ca9487533e0492"
)
BLOG = "https://plotly.com/blog/gemini-4-carbon-plotly-data-analytics-bench/"
NOTES = "https://ai.google.dev/gemini-api/docs/changelog"
MIGRATE = "https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-carbon#migrate-from-gemini-4-argon"
PRICE = "https://ai.google.dev/gemini-api/docs/pricing"
CACHE = "https://ai.google.dev/gemini-api/docs/caching"


def read(path):
    return (HERE / path).read_text(encoding="utf8").strip()


def render(zh):
    def t(en, cn):
        return cn if zh else en

    lang = t("en", "zh-CN")
    target = SITE + t("", "zh/")
    logo = t("Deadline", "交付线")
    title = t("Five correct. How many on time?", "五次都答对，几次赶得上？")
    description = t(
        "Move a deadline across ten public Gemini 4 runs. Then compare your own paired tasks, including late answers and retries. Local CSV, no key.",
        "同一道数独，两款 Gemini 4 模型各答对五次。移动交付线，看看程序何时才收到结果。用同一批任务的两组记录复算，包含迟到和重试。",
    )
    guide = REPO.replace("/tree/main/", "/blob/main/") + t(
        "/README.md", "/README.zh.md"
    )
    data = json.loads(read("observed.json"))
    sweep = data["sweep"]
    diff = sum(
        r["to"] - r["start"] + 1 for r in sweep if r["counts"][:2] != r["counts"][2:]
    )
    assert diff == 110 and len(data["data"]) == 10
    intervals = "".join(
        f'<tr><th scope="row">{r["start"]}–{r["to"]}</th>'
        f"<td>{r['counts'][0]} · {r['counts'][1]}</td>"
        f"<td>{r['counts'][2]} · {r['counts'][3]}</td></tr>"
        for r in sweep
    )
    script = "\n".join(
        [
            "'use strict';",
            read("src/logic.js"),
            "const ZH = " + json.dumps(zh) + ";",
            "const TRACE = " + json.dumps(data["data"], separators=(",", ":")) + ";",
            "const DEMO = " + json.dumps(read("examples/attempts.csv")) + ";",
            read("src/ui.js"),
        ]
    )
    assert "</script" not in script.lower()
    csp = b64encode(hashlib.sha256(script.encode()).digest()).decode()
    cards = "".join(
        f"""<section class="receipt" aria-labelledby="side{i}">
<div class="row"><h2 id="side{i}"></h2><span class="plain" id="pass{i}"></span></div>
<div class="big" id="del{i}"></div><p class="tick" id="label{i}"></p>
<div class="marks" id="marks{i}" aria-hidden="true"></div>
<div class="row rate"><span>{t("Cost / on time", "每次按时合格成本")}</span><strong id="unit{i}"></strong></div>
</section>"""
        for i in range(2)
    )
    cells = "".join(
        f'<tr><th scope="row">{label}</th><td id="{field}0"></td><td id="{field}1"></td></tr>'
        for field, label in [
            ("tasks", t("Tasks or runs", "任务或作答次数")),
            ("attempts", t("Billable calls", "计入的调用次数")),
            ("sum", t("All calls, USD", "全部费用 · 美元")),
            ("share", t("Thinking share of cost", "思考占费用比")),
            ("ok", t("Accepted, no time limit", "不限时合格")),
            ("late", t("Accepted late", "合格但迟到")),
            ("fails", t("Unaccepted", "未通过")),
            ("hit", t("Accepted on time", "按时合格")),
            ("mean", t("USD per on-time result", "每次按时合格 · 美元")),
        ]
    )
    anchor = t("Reprice my tasks", "复算自己的任务")
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer"><meta name="color-scheme" content="light">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{csp}'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'">
<title>{title} · Gemini 4 / {logo}</title>
<meta name="description" content="{html.escape(description)}"><link rel="canonical" href="{target}">
<link rel="alternate" hreflang="zh-CN" href="{SITE}zh/"><link rel="alternate" hreflang="en" href="{SITE}">
<meta property="og:type" content="website"><meta property="og:url" content="{target}">
<meta property="og:title" content="{title}"><meta property="og:description" content="{html.escape(description)}">
<meta property="og:image" content="{SITE}preview{t("", "-zh")}.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:,">
<style>{read("src/style.css")}</style></head>
<body><header><div class="wrap top">
<span class="brand"><svg width="34" height="26" viewBox="0 0 34 26" aria-hidden="true"><path d="M0 7h22M12 19h22" stroke="currentColor" stroke-width="4"/><circle cx="24" cy="7" r="5" fill="#1259b2"/><circle cx="10" cy="19" r="5" fill="#00815e"/></svg>{logo}</span>
<nav><a href="#check">{anchor}</a><a href="{guide}">GitHub</a><a href="{t("zh/index.html", "../index.html")}" hreflang="{t("zh-CN", "en")}">{t("中文", "EN")}</a></nav></div></header>
<main class="wrap">
<div id="live" role="status" class="sr"></div>
<noscript>{t("Enable JavaScript for calculations, or check the numeric table below.", "请开启 JavaScript 进行试算，也可直接核对下方区间表。")}</noscript>
<section id="play" aria-labelledby="title">
<div class="row intro"><p class="eyebrow">GEMINI 4　/　ARGON → CARBON</p>
<a class="badge" href="#when">{t("API reroute · Dec 15, 2026", "2026.12.15　自动切换")} ↘</a></div>
<h1 id="title">{title}</h1>
<p class="lead" id="lead">{t("One Sudoku, five tries per model. Move the cutoff. Then switch clocks.", "同一道数独，每款模型各试五次。移动交付线，再换一种计时方式。")}</p>
<div class="board">
<div class="desk">
<div class="row"><span id="kind"></span><span id="tag"></span></div>
<div id="clock" role="group" aria-label="{t("Timing method", "计时方式")}">
<button data-clock="update_ms">{t("Server updated", "服务端更新")}</button>
<button data-clock="elapsed_ms">{t("First poll with result", "程序查到结果")}</button>
</div>
<div class="control">
<label for="seconds">{t("Deadline", "交付线")}</label><strong id="num"></strong>
</div>
<input type="range" id="seconds" min="350" max="900" value="400" step="1">
<div class="row limits" aria-hidden="true"><span id="low"></span><span id="high"></span></div>
<div class="quick" id="presets"></div>
<div id="precise" hidden><label for="ms">{t("Exact cutoff in milliseconds", "精确到毫秒")}</label><input type="text" id="ms" inputmode="numeric" autocomplete="off" maxlength="8"></div>
<p class="small" id="clocknote"></p>
</div>
<div class="tickets">{cards}<p id="answer"></p></div>
</div>
<p class="plain" id="basis"></p>
<div class="bar actions">
<button id="demo">{t("Try six paired tasks", "试试六个配对任务")}</button>
<a href="#check">{anchor} ↓</a>
<a id="link" href="#poll-400">{t("Link to example", "示例链接")} ↗</a>
<button class="link" id="reset" hidden>{t("Clear and restore Sudoku", "清除并回到数独")}</button>
</div>
<p id="error" role="alert" hidden></p>
</section>
<section class="wide" id="detail" aria-labelledby="detailTitle">
<div class="side">
<p class="eyebrow">01　/　{t("ACCEPTANCE", "验收")}</p>
<h2 id="detailTitle">{t("What did each delivery cost?", "交付一次花多少？")}</h2>
<p>{t("Charge all calls, including retries, failures and late answers. Divide by the number of tasks that passed by the deadline. An empty denominator has no unit price.", "失败、重试、迟到都算钱。把整批费用除以按时合格的任务数。一次都没按时交付时，单位成本无定义。")}</p>
<p id="match" class="callout"></p>
<p id="overlap"></p>
<details id="cases" hidden><summary>{t("Inspect task numbers on this device", "在本机查看任务序号")}</summary>
<p id="lost"></p><p id="won"></p><p class="small">{t("Up to 50 per group. Omitted from exports and the print sheet.", "每组最多 50 个，下载和打印不含这些序号。")}</p></details>
<div class="bar"><button id="save">{t("Save summary", "下载汇总")}</button><button id="print">{t("Print", "打印")}</button></div>
</div>
<div class="report">
<table><caption id="caption"></caption><thead><tr><th scope="col">{t("Metric", "指标")}</th><th scope="col" id="col0"></th><th scope="col" id="col1"></th></tr></thead><tbody>{cells}</tbody></table>
<p class="small">{t("December 2026 Standard text rates. No model calls, tools or discounts. Excludes the January write premium. Display amounts rounded.", "按 2026 年 12 月 Standard 文本原价复算。没有发出模型请求，不含工具、折扣或 1 月的写入加价。显示金额经舍入。")}</p>
</div>
</section>
<section id="timeline" aria-labelledby="history">
<p class="eyebrow">02　/　{t("THE TWO CLOCKS", "两种时钟")}</p>
<h2 id="history">{t("When did the app find out?", "程序什么时候才知道？")}</h2>
<p>{t("Each row follows one background attempt. The two dots mark the server update and the first poll that saw completion. Both times start at submission.", "每行一次后台请求。空心点是服务端更新时间，实心点是程序第一次轮询得到结果。两者从同一提交时刻起算。")}</p>
<div class="trails" id="trails" aria-hidden="true"></div>
<p id="sweepnote">{t("The 400-second example was picked after looking at the data. Across all whole-second cutoffs from 1 to 900, 110 change at least one count when you switch clocks. These cutoffs overlap. They are not independent trials.", "400 秒是看过数据后挑的例子。1 到 900 秒中，有 110 个整秒会因计时口径改变至少一边的数量。各条交付线重复使用同一批记录，彼此不独立。")}</p>
<details><summary>{t("See every interval and all ten attempts", "展开全部区间和十条记录")}</summary>
<div class="duo">
<table><caption>{t("Correct by cutoff · Argon / Carbon", "按时合格次数 · Argon / Carbon")}</caption>
<thead><tr><th scope="col">{t("Seconds", "秒")}</th><th scope="col">{t("Updated", "更新")}</th><th scope="col">{t("Observed", "查到")}</th></tr></thead>
<tbody>{intervals}</tbody></table>
<div><table id="ten"><caption>{t("From submission, seconds", "自提交起的秒数")}</caption><thead><tr><th scope="col">{t("Run", "次数")}</th><th scope="col">{t("Updated", "更新")}</th><th scope="col">{t("Observed", "查到")}</th></tr></thead><tbody></tbody></table>
<p class="small">{t("Update time crosses two clocks and the server timestamp has only second precision. Polling, queueing, network and clock offset may contribute. These gaps do not isolate server speed.", "更新时间跨两台时钟，服务端时间戳只有秒级精度。轮询间隔、队列、网络和时钟差都可能影响观察，无法单独推断服务器速度。")}</p></div></div>
</details>
</section>

<section id="check" aria-labelledby="own">
<p class="eyebrow">03　/　{t("LOCAL ONLY", "仅本地处理")}</p>
<h2 id="own">{anchor}</h2>
<div class="duo">
<div>
<p>{t("Use one CSV for both runs. Each row is a billed text attempt. Assign the same numeric task IDs on each side. Include every retry. Keep real IDs, keys and prompts out.", "两轮合用一个 CSV，每次计费的文本调用占一行。两边用同一套数字任务序号，重试也记上。请勿放真实身份标识、密钥或提示词。")}</p>
<p>{t("The page makes no network requests after loading. Save this HTML first to work offline. Changing pages clears the report here. Downloads are yours to keep safe.", "页面加载后不主动联网，可先保存网页再断网打开。离开前可点清除。下载和打印包含金额及合格率，请妥善保管。")}</p>
<div class="bar"><button id="template">{t("Download example CSV", "下载示例 CSV")}</button><button id="try">{t("Load example", "载入示例")}</button></div>
</div>
<div class="drop">
<label for="file">{t("Choose a paired CSV", "选择配对 CSV")}</label>
<input id="file" type="file" accept=".csv,text/csv">
<p class="small">{t("4 MB · 100,000 rows · UTF-8 · no quotes, spaces, formulas or extra columns. Local checks cannot detect missing costs or absent tasks on both sides.", "4 MB · 10 万行 · UTF-8。不含引号、空格、公式或多余列。无法识别两边一起漏掉的任务或没有记下的费用。")}</p>
<button id="clear" class="link">{t("Clear local results", "清除本地结果")}</button>
</div></div>
<details open><summary>{t("Columns and retry rules", "字段和重试规则")}</summary>
<code>run,task,attempt,elapsed_ms,input,cached,output,thinking,ok</code>
<ul><li>{t("Use before or after, a positive task number, and attempts starting at 1. Within a task, cumulative elapsed_ms must never go backwards. Include waiting and retries. Stop at the first accepted answer. Set ok to 1 for accepted, 0 otherwise. The deadline is inclusive.", "run 填 before 或 after，task 用正整数。每个任务的 attempt 从 1 连续递增。elapsed_ms 是从任务开始算起的毫秒，含等待和重试，不能倒退。ok 为 1 即通过，之后不能再试，未通过填 0。刚好踩线也合格。")}</li>
<li>{t("Token counts per attempt. input includes cached reads. output excludes thinking. Every value must be known. Drop no late rows. Separate tools, parallel retries, batch and special prices. This reclassifies saved attempts, without simulating cancellation.", "每次调用都填已知 token 数。input 包含 cached，output 不含 thinking。保留迟到记录。工具、并行重试、批量和特殊价要分开处理。拖动仅重算合格数，未模拟取消请求。")}</li>
<li>{t("Set the acceptance rule and cutoff before testing. Compare identical tasks and record actual model versions separately. Changing timeout behavior requires a new run.", "测试前写下验收条件和期限，固定任务并另外保存实际模型版本。真正改变超时及重试策略需要重测。")}</li></ul>
<p><a href="{guide}">{t("Convert usage metadata locally with Python", "本地转换用量元数据")}</a> · <a href="https://tryu-ai.github.io/one-more-number/{t("", "zh/")}lab/#score">{t("Try a separate 144-prompt reasoning set", "另测一套 144 题推理任务")}</a></p>
</details></section>
<section id="when" aria-labelledby="policy">
<p class="eyebrow">04　/　{t("SCOPE", "适用范围")}</p>
<h2 id="policy">{t("What changes on December 15?", "12 月 15 日，变的是什么？")}</h2>
<div class="duo"><div>
<h3>{t("Same list rates, new route", "原价相同，路由改变")}</h3>
<p>{t("Google says that from Dec 15, 2026 requests to gemini-4-argon route to gemini-4-carbon. Preserve earlier Argon results. Check actual model version, thinking level, output limit, retries and timeouts. A model name alone will no longer identify the old model.", "按 Google 公告，2026 年 12 月 15 日起，gemini-4-argon 请求自动路由至 gemini-4-carbon。请保留旧记录，核验实际模型版本、思考档位、输出上限、重试与超时设置。之后只看请求名称已无法识别旧模型。")}</p>
<p>{t("Both models moved off introductory rates after Nov 30. This page uses Standard USD per million tokens of $4 input, $0.20 cached input and $20 output including thoughts. A separate cache-write change is scheduled for Jan 12, 2027.", "两款模型的优惠期都在 11 月 30 日结束。这里每百万 token 按普通输入 4 美元、缓存读取 0.20 美元、含思考的输出 20 美元计算。2027 年 1 月 12 日另有缓存写入规则变化。")}</p>
<p class="refs"><a href="{NOTES}">{t("Release notes", "公告")}</a> · <a href="{MIGRATE}">{t("Migration", "迁移")}</a> · <a href="{PRICE}">{t("Pricing", "价格")}</a> · <a href="{CACHE}">{t("Caching", "缓存")}</a> · <a href="{t('../cache/index.html','../../cache/zh/index.html')}">{t("Compare writes","写入试算")}</a></p>
</div><div>
<h3>{t("One puzzle, no leaderboard", "一题不足以排名")}</h3>
<p>{t("On Nov 10, gnana70 ran ten background Interactions at high thinking. We independently solved the puzzle, verified the ten answers, and repriced reported token counts at December rates. These are repeated runs on one prompt. No paired task claims.", "11 月 10 日，gnana70 以高思考档做了十次后台调用。我们独立求解并核验十份答案，按 12 月的价格复算记录中的用量。同一道题重复多次，不能当成五组独立任务。")}</p>
<p>{t("Carbon has a lower median here. On Plotly’s 43 analytics questions the reported median was 93 seconds for Carbon and 23 for Argon. Those tests have different tasks and setups. A median cannot give an on-time success count.", "本题 Carbon 的中位时间更短。Plotly 的 43 道数据分析题中，Carbon 的中位时间为 93 秒，Argon 为 23 秒。两组任务和运行条件不同，也不能从中位数还原按时合格数。")}</p>
<p class="refs"><a href="{SOURCE}">gnana70 · MIT</a> · <a href="{BLOG}">Plotly</a> · <a href="{guide}">{t("Replay and limits", "复算与局限")}</a></p>
</div></div></section>
</main>
<footer><div class="wrap row"><span>{t("Independent study", "独立研究")} · 2026.12.14</span><a href="{t("../index.html", "../../zh/index.html")}">{t("Qwen migration", "千问迁移")}</a><a href="{t("../week/index.html", "../../week/zh/index.html")}">{t("Cost per account", "账号周成本")}</a></div></footer>
<section id="sheet" hidden aria-label="{t("Print summary", "打印汇总")}"></section>
<script>{script}</script>
</body></html>
"""


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    opt = cli.parse_args()
    for language in (False, True):
        p = HERE / ("zh" if language else "") / "index.html"
        out = render(language).encode()
        if opt.check:
            if p.read_bytes() != out:
                raise SystemExit("Rebuild " + str(p.relative_to(HERE)))
        else:
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(out)
        print(p.relative_to(HERE), len(out))
