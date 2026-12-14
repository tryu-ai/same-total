"use strict";
const $ = (s) => document.querySelector(s),
  all = (s) => Array.from(document.querySelectorAll(s));
const repo = "https://github.com/tryu-ai/same-total";
const card =
  "https://huggingface.co/datasets/end-close/recbench/blob/8cf65de21434a480cb3a499e3c39246c9e8b744a/README.md";
const fmt = (n) => n.toLocaleString("en-US"),
  pct = (a, b, d = 2) => ((a / b) * 100).toFixed(d) + "%";
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
const api = globalThis.SameTotal,
  samples = inputs.csv.slice(0, 2),
  demo = api.compare(...samples);
const main = $("#main"),
  $foot = $("#footer");
let zh = false,
  section = "",
  step = 0,
  answer = [],
  tier = "large",
  kind = "ledger",
  result = null,
  source = "demo",
  tab = "hidden",
  page = 0,
  revision = 0;
const t = (en, cn) => (zh ? cn : en);
const pages = ["play", "check", "study"];
const hash = (x, c = zh) => "#" + (x === "play" ? "" : x + "-") + (c ? "zh" : "en");
const curr = (key) => (section === key ? ' aria-current="page"' : "");
const link = (key, label, cls = "") =>
  `<a class="${cls}" href="${hash(key)}"${curr(key)}>${label}</a>`;
const ext = (url, label) =>
  `<a href="${url}" target="_blank" rel="noreferrer noopener">${label} ↗</a>`;
function save(name, content) {
  const u = URL.createObjectURL(new Blob([content], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = u;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(u), 30000);
}
function nav() {
  const h = location.hash.toLowerCase().slice(1);
  const target = pages.find((k) => h.startsWith(k + "-") || h === k) || "play";
  if (section === "check" && target !== "check") clearFiles();
  revision++;
  section = target;
  zh = h ? h.endsWith("zh") : navigator.language.toLowerCase().startsWith("zh");
  document.documentElement.lang = zh ? "zh-Hans" : "en";
  document.title = t(
    "Same Total · Equal amounts, different transactions",
    "Same Total · 两份报表金额相同，明细也一样吗？",
  );
  $("#word").href = hash("play");
  $("#nav").innerHTML = pages
    .map((p, i) =>
      link(
        p,
        [t("Challenge", "找不同"), t("CSV check", "检查报表"), t("100M study", "一亿笔实验")][i],
      ),
    )
    .join("");
  $("#opts").innerHTML =
    `<a class="lang" href="${hash(section, !zh)}">${t("中文", "English")}</a>${ext(repo, "GitHub")}`;
  $foot.innerHTML = `<div><b>Same Total</b> · tryu-ai · ${t("Built with AI assistance", "AI 辅助开发")}</div><div><a id="meter" href="tokens/${zh ? "zh/" : ""}index.html">${t("Compare Qwen migration costs", "复核千问换型成本")} →</a></div><div><a id="renew" href="renew/${zh ? "zh/" : ""}index.html">${t("Check commissions and refunds", "核对分成和退款")} →</a></div><div>${ext(repo + "/blob/main/NOTICE", t("Credits", "来源"))} ${ext(repo + "/blob/main/LICENSE", "Apache 2.0")}</div>`;
  ({ play, check, study })[section]();
  window.scrollTo(0, 0);
}
function label(str) {
  return `<div class="eyebrow"><span class="dot"></span>${str}</div>`;
}
function lead(kicker, head, desc) {
  return `<section class="lead">${label(kicker)}<h1>${head}</h1><p class="sub">${desc}</p></section>`;
}
function rows(file, p) {
  const out = [];
  api.read(file, "", (x) => {
    if (x.p === p) out.push([x.id, x.v]);
  });
  return out;
}
const plays = [
  ["P1", 0, ["T2", "T4"]],
  ["P3", 1, ["T6", "T7"]],
  ["P4", 2, ["T8", "T9"]],
  ["P5", 3, []],
];
function cash(v, c) {
  const s = api.display(v < 0n ? -v : v).split(".");
  return (
    (v < 0n ? "−" : "") +
    s[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",") +
    (c === "JPY" ? "" : "." + (s[1] || "").padEnd(2, "0"))
  );
}
function play() {
  const [code, solution, marked] = plays[step],
    info = demo.groups.find((v) => v.p === code);
  const ok = answer[step] === solution,
    done = answer[step] !== undefined;
  const score = answer.filter((a, i) => plays[i][1] === a).length;
  const options = [
    t("A different ID", "编号被换了"),
    t("One ID twice", "有编号重复"),
    t("Offsetting changes", "金额互相抵消"),
    t("Identical details", "明细完全一致"),
  ];
  const explanation = [
    t(
      "T2 became T4. Both are worth 24.00. In the next payout T4 became T2. Even totals per ID across both payouts look right.",
      "T2 换成了 T4，两笔都是 24.00。下一批里，T4 又换成了 T2。即使跨批次按每个编号求和，也看不出问题。",
    ),
    t(
      "T6 appears twice in B and T7 is missing. Both are worth 18. Check both records before discarding anything.",
      "右边有两笔 T6，少了一笔 T7，两笔都是 18。需核对原始记录，不能直接删一行。",
    ),
    t(
      "T8 decreased by 2. The refund on T9 also shrank by 2. These changes cancel out in the total.",
      "T8 少收 2，T9 少退 2。两行都变了，合计金额不变。",
    ),
    t(
      "These four fields agree. Even a perfect comparison cannot detect a mistake shared by both files.",
      "两份表的四个字段相同。如果两份表来自同一份有误的上游记录，仍然发现不了。",
    ),
  ];
  const slips = samples
    .map((s, i) => {
      const items = rows(s, code),
        v = items.reduce((n, x) => n + x[1], 0n);
      return `<article class="slip"><div class="sliptop row"><b>${i ? "B" : "A"}</b><span>${code} · ${info.c}</span></div>
  <div class="slipbody">${items.map(([id, amount]) => `<div class="line row ${done && marked.includes(id) ? "marked" : ""}"><span>${id}</span><span>${cash(amount, info.c)}</span></div>`).join("")}</div>
  <div class="total row"><small>${items.length} ${t(items.length === 1 ? "row" : "rows", "笔")}</small><strong>${cash(v, info.c)}</strong></div><div class="stripe"></div></article>`;
    })
    .join("");
  const finished = step === plays.length - 1;
  main.innerHTML = `<section class="puzzle"><div class="intro">
  ${label(t("Four rounds · Synthetic records", "四题挑战 · 虚构数据"))}
  <h1>${t("Same total.<br><em>Same entries?</em>", "总额对上了。<br><em>明细也对吗？</em>")}</h1>
  <p class="sub">${t("Both exports show the same number of transactions and the same net amount. What changed in batch " + code + "?", "两份报表的笔数和净额完全相同。看看 " + code + " 这一批，哪儿有变化？")}</p>
  <div class="progress row" aria-label="${step + 1} / 4">${plays.map((v, i) => `<i class="${i === step ? "active" : ""} ${answer[i] !== undefined ? (answer[i] === v[1] ? "good" : "bad") : ""}"></i>`).join("")}<b>0${step + 1} / 04</b></div>
  </div><div class="board"><div class="boardtop row"><span>${t("NET AMOUNT", "结算净额")}</span><span>${t("BATCH", "批次")}  ${code}</span></div><div class="slips">${slips}</div><div class="boardbottom">${t("ID at left · Net amount at right", "左侧为交易编号 · 负数冲减合计")}</div></div>
  <div id="playbottom">
   ${
     done
       ? `<div class="explain" role="status"><b class="${ok ? "teal" : "rust"}">${ok ? t("Correct", "答对了") : t("Look again", "再看一眼")} · ${options[solution]}</b><p>${explanation[step]}</p>
    <div class="row actions"><button class="solid" id="next">${finished ? t("Play again", "再试一次") : t("Next pair →", "下一组 →")}</button>
    <span>${t("Score", "答对")} ${score} / ${answer.length}</span>${finished ? link("check", t("Try the full file →", "核对整张表 →")) : ""}</div></div>`
       : `<div class="choices">${options.map((x, i) => `<button data-choice="${i}"><span>${i + 1}</span>${x}</button>`).join("")}</div>`
   }
  </div></section>
  <section class="paths">${link("check", `<span class="k">CSV / 01</span><h2>${t("Compare two exports", "检查两份报表")} <span>↗</span></h2><p>${t("Find shifted IDs, duplicates and offsetting amounts on your device. No sign-in.", "离线检查编号、批次和金额差异，导出复核行号。")}</p>`, "path")}
  ${link("study", `<span class="k">DATA / 02</span><h2>${t("What did 100M rows reveal?", "一亿笔实验发现了什么？")} <span>↗</span></h2><p>${t("A separate synthetic study. An early rule made zero false links and still missed 934 pieces.", "独立合成实验。第一版规则没有一条错误链接，却少连了 934 笔明细。")}</p>`, "path")}</section>`;
  all("[data-choice]").forEach(
    (b) =>
      (b.onclick = () => {
        answer[step] = +b.dataset.choice;
        play();
        $("#next").focus({ preventScroll: true });
      }),
  );
  if (done)
    $("#next").onclick = () => {
      step = finished ? 0 : step + 1;
      if (finished) answer = [];
      play();
      $("[data-choice]").focus({ preventScroll: true });
    };
}

function clearFiles() {
  revision++;
  result = null;
  source = "demo";
  tab = "hidden";
  page = 0;
}
function stat(value, title, cls = "") {
  return `<div class="stat ${cls}"><strong>${value}</strong><span>${title}</span></div>`;
}
function caption(k) {
  const labels = {
    duplicate: ["Repeated ID", "编号重复"],
    move: ["Changed payout", "批次改变"],
    amount: ["Net changed", "净额改变"],
    multiple: ["Multiple fields", "多项改变"],
    currency: ["Currency changed", "币种改变"],
    onlyA: ["Only in A", "仅 A 有"],
    onlyB: ["Only in B", "仅 B 有"],
    hidden: ["Equal totals, different rows", "总额相同，明细改变"],
    review: ["Repeated key", "编号待核"],
    clear: ["Same fields", "四项一致"],
    visible: ["Count or total differs", "笔数或合计改变"],
  };
  return t(...labels[k]);
}
function check() {
  main.innerHTML =
    lead(
      t("Local comparison · Two CSVs", "本机核对 · 两份 CSV"),
      t("Did every entry <em>land in the right payout?</em>", "每笔钱的<em>批次都对吗？</em>"),
      t(
        "Compare two versions of the same automatic-payout export. Use one account, identical dates, the same scope and stable transaction IDs. This does not compare deposits with orders.",
        "核对同一账户、同一时段、同一范围的两版自动打款明细。两边必须保留相同的余额流水编号。银行入账和订单不能直接使用。",
      ),
    ) +
    `<div class="box inputbox">
 <div class="row head"><strong>${t("Four fields only", "只接收四列")}</strong><div class="downloads"><button class="text" id="aFile">${t("Example A ↓", "样本 A ↓")}</button> <button class="text" id="bFile">${t("Example B ↓", "样本 B ↓")}</button></div></div>
 <code class="columns">${api.columns.join(",")}</code>
 <details><summary>${t("Format, limits & privacy", "字段说明、限制与隐私")}</summary>
 <div class="help"><p>${t("The columns follow Stripe’s itemized payout reconciliation report v7. Use one full export and a second representation with the same IDs, for example before and after an import. Keep one row per balance movement. Do not use order IDs or recompute the reference from the file being checked.", "采用 Stripe 自动打款逐笔报表第 7 版的四个字段。可对照原始导出和导入后保留相同编号的表。每次余额变动占一行。订单号不能替代流水编号。基准表若从待查表反推，就无法独立复核。")}</p>
 <p>${t("Two stable IDs, three currency letters and signed net in major currency units. Use a decimal point, no thousands separators and at most 8 decimals. IDs are case-sensitive ASCII letters or digits, then letters, digits, underscores or hyphens, at most 96 characters. UTF-8 CSV, comma, up to 100,000 rows and 12 MiB per file. Any column order. One line per record. Empty or extra columns are rejected.", "依次为打款编号、余额流水编号、三字母币种和带正负号的净额。按元等主单位，小数点后最多 8 位，不加千分位。编号区分大小写，限 96 位，首位为英文字母或数字，后续还可使用连字符或下划线。每份文件 UTF-8 逗号分隔，最多 10 万行、12 MiB。列序可换，每条记录占一行。多列或空项将整表退回。")}</p>
 <p>${t("Save the standalone index.html from the repository, disconnect, then use authorized, redacted exports on a trusted device. Use project.py locally to remove extra columns and replace both ID columns consistently. Amounts remain sensitive. No upload, analytics or local storage. Extensions, screenshots, downloads and backups can retain data.", "可把仓库的 index.html 单独存到本机，断网后在可信设备打开。只用有权处理的脱敏表。project.py 可在本机同步替换两边编号，删除多余列。金额仍敏感。页面没有上传、分析脚本或本地存储，浏览器扩展、截图、下载和备份仍可能留下数据。")}</p>
 <p>${ext("https://docs.stripe.com/reports/payout-reconciliation", t("Field source", "字段出处"))} · ${ext(repo + "/blob/main/project.py", t("Local projection script", "本地预处理"))}</p></div></details>
 <div class="files">${["A", "B"].map((v, i) => `<label class="chooser"><b>${v}　${i ? t("After", "待查表") : t("Before", "基准表")}</b><input type="file" accept=".csv,text/csv" id="input${v}"></label>`).join("")}</div>
 <div class="row actions"><button id="go" class="solid" disabled>${t("Compare on device →", "在本机比较 →")}</button>
 <button id="demo">${t("Use sample", "载入示例")}</button><button id="clear" class="text">${t("Clear", "清空")}</button></div>
 <p class="small">${t("Only redacted data. No upload. Switch tabs here to clear your inputs. This page never modifies a file.", "只选脱敏表，全程在本机核对，不改原件。切换到其他功能时清空输入。")}</p><div role="status" id="status"></div></div>
 <section id="result"></section>
 <p class="note">${t("Both exports can share the same mistake. Review repeated IDs at the source. Never delete entries or move money on the basis of this tool. The CSV check is independent of the synthetic matching study.", "两份报表可能同时出错。重复编号需要回到源头核实。请勿据此删账或转款。此处比较四个字段，与一亿笔合成研究使用的匹配规则各自独立。")}</p>`;
  $("#aFile").onclick = () => save("example-a.csv", samples[0]);
  $("#bFile").onclick = () => save("example-b.csv", samples[1]);
  $("#clear").onclick = () => {
    clearFiles();
    source = "empty";
    check();
  };
  $("#demo").onclick = () => {
    clearFiles();
    check();
  };
  const inputs = [$("#inputA"), $("#inputB")];
  for (const box of inputs)
    box.onchange = () => {
      clearFiles();
      source = "empty";
      $("#result").replaceChildren();
      $("#status").textContent = "";
      $("#go").disabled = !inputs.every((v) => v.files.length === 1);
    };
  $("#go").onclick = async () => {
    const files = inputs.map((x) => x.files[0]);
    if (!files.every(Boolean)) return;
    const run = ++revision;
    source = "empty";
    result = null;
    $("#go").disabled = true;
    $("#result").replaceChildren();
    $("#status").textContent = t("Comparing…", "核对中…");
    try {
      const values = await Promise.all(
        files.map(async (file, i) => {
          const side = i ? "B" : "A";
          if (file.size > api.maxBytes) throw new api.Fault("size", side);
          return api.fromBytes(new Uint8Array(await file.arrayBuffer()), side);
        }),
      );
      if (revision !== run) return;
      result = api.compare(...values);
      source = "file";
      page = 0;
      tab = result.totals.hidden ? "hidden" : result.findings.length ? "review" : "all";
      $("#status").textContent = "";
      renderResult();
    } catch (e) {
      if (revision !== run) return;
      const msg = {
        encoding: ["Use UTF-8", "请用 UTF-8"],
        size: ["Over 100,000 rows or 12 MiB", "超过 10 万行或 12 MiB"],
        empty: ["Header and at least one row required", "缺少表头或数据行"],
        width: ["Keep exactly four columns", "请只保留四列"],
        header: ["Use the four headers shown", "请检查四个表头"],
        quotes: ["Malformed quotes", "引号不成对"],
        currency: ["Use a three-letter currency", "请使用三字母币种"],
        key: ["Missing or invalid ID", "编号缺失或不合规"],
        amount: ["Check the net format", "请检查净额格式"],
        row: ["Invalid or blank row", "空行或格式错误"],
      };
      const fault = e instanceof api.Fault;
      $("#status").textContent =
        t("No result. ", "本次没有结果。") +
        (fault
          ? e.side + " " + (e.row ? t("line ", "第 ") + e.row + " · " : "") + t(...msg[e.code])
          : t("Read failed.", "读取失败。"));
    } finally {
      if (run === revision) $("#go").disabled = false;
    }
  };
  if (source === "demo") result = demo;
  if (result) renderResult();
}
function renderResult() {
  const r = result;
  const modes = [
    ["hidden", t("Hidden changes", "隐蔽差异")],
    ["review", t("All exceptions", "全部疑点")],
    ["all", t("Payouts", "逐批汇总")],
  ];
  const forward = t("Next →", "后页 →"),
    back = t("← Previous", "← 前页");
  const isGroups = tab === "all";
  const data = isGroups
    ? r.groups
    : tab === "hidden"
      ? r.findings.filter((x) => x.hidden)
      : r.findings;
  const cap = 12,
    count = Math.max(1, Math.ceil(data.length / cap));
  page = Math.min(count - 1, Math.max(0, page));
  function ids(xs) {
    const one = (x) =>
      `<div class="amount"><span>${t("Line", "行")} ${x.i} · ${esc(x.k)}</span><b>${api.display(x.v)}</b></div>`;
    if (!xs.length) return "—";
    return (
      xs.slice(0, 3).map(one).join("") +
      (xs.length > 3
        ? `<small>+ ${fmt(xs.length - 3)} ${t("more in line report", "行见导出")}</small>`
        : "")
    );
  }
  function group(x) {
    return `<tr><th scope="row">${esc(x.k)}</th><td><b class="${x.status === "clear" ? "teal" : "rust"}">${caption(x.status)}</b></td>${x.n.map((n, i) => `<td><div class="amount"><span>${fmt(n)} ${t(n === 1 ? "row" : "rows", "笔")}</span><b>${x.total[i]}</b></div></td>`).join("")}</tr>`;
  }
  function finding(x) {
    return `<tr><th scope="row">${esc(x.id)}</th><td>${caption(x.issue)}${x.issue === "multiple" ? " · " + x.changed.map(caption).join(" / ") : ""}</td><td>${ids(x.a)}</td><td>${ids(x.b)}</td></tr>`;
  }
  const headings = [
    isGroups ? t("Payout / unit", "批次 / 币种") : t("ID", "流水编号"),
    t("Finding", "结果"),
    "A",
    "B",
  ];
  $("#result").innerHTML =
    `<div class="row head"><h2>${source === "demo" ? t("Sample · invented data", "示例 · 虚构记录") : t("Local files", "本机文件")}</h2>
 <button id="rows" ${r.findings.length ? "" : "disabled"}>${t("Line report ↓", "导出行号 ↓")}</button></div>
 <div class="stats">${stat(fmt(r.totals.hidden) + " / " + fmt(r.groups.length), t("Groups with hidden changes", "有隐蔽差异的批次 / 币种组"), r.totals.hidden ? "warn" : "")}
 ${stat(fmt(r.exact), t("Identical unique pairs", "唯一且相同的流水对"))}
 ${stat(fmt(r.findings.length), t("IDs needing review", "需复核的编号"))}
 ${stat(r.reviewRows.map(fmt).join(" / "), t("Review lines in A / B", "待核行数 A / B"))}</div>
 <p class="small">${t("A and B have " + fmt(r.n[0]) + " and " + fmt(r.n[1]) + " rows. Hidden means equal counts and net per payout and currency, but different entries. IDs repeated anywhere are held even if identical on both sides.", "A 有 " + fmt(r.n[0]) + " 行，B 有 " + fmt(r.n[1]) + " 行。隐蔽差异指同一批次、同一币种、笔数和净额相同，但明细不同。任一边有重复编号就整组待核。")}</p>
 <div class="row tabs">${modes.map(([k, l]) => `<button data-tab="${k}" aria-pressed="${k === tab}">${l}</button>`).join("")}</div>
 <div class="tablewrap" tabindex="0"><table><thead><tr>${headings.map((s) => `<th scope="col">${s}</th>`).join("")}</tr></thead><tbody>${
   data.length
     ? data
         .slice(page * cap, (page + 1) * cap)
         .map(isGroups ? group : finding)
         .join("")
     : `<tr><td colspan="4">${t("No items in this view. Check the other tabs.", "当前分类没有条目，可切换其他分类。")}</td></tr>`
 }</tbody></table></div>
 <div class="row pager"><button id="prev" ${page ? "" : "disabled"}>${back}</button>${fmt(data.length)} · ${page + 1} / ${count}<button id="more" ${page + 1 < count ? "" : "disabled"}>${forward}</button></div>
 <p class="small">${t("Download includes all exception groups, issue codes and line numbers in these four-column CSVs, including the header as line 1. No ID or amount. Groups may touch both hidden and visible differences.", "导出包含所有待核项、问题代码、分组序号和四列表中的行号。表头算第 1 行，不含原编号及金额。同一编号可能同时关联隐蔽和普通差异。")}</p>`;
  $("#rows").onclick = () => save("review-lines.csv", api.details(result));
  all("[data-tab]").forEach(
    (b) =>
      (b.onclick = () => {
        tab = b.dataset.tab;
        page = 0;
        renderResult();
      }),
  );
  $("#prev").onclick = () => {
    page--;
    renderResult();
  };
  $("#more").onclick = () => {
    page++;
    renderResult();
  };
}

function study() {
  const isL = kind === "ledger",
    data = inputs.data[tier],
    methods = data[kind],
    n = Object.values(methods)[0].n;
  const h = methods.hold || methods.reference,
    b = methods.batch || methods.anchored,
    raw = methods.eager || methods.amount;
  const menu = [
    ["small-pilot", t("Pilot", "最初试跑")],
    ["small", t("1M · dev", "百万 · 开发")],
    ["medium", t("10M", "千万")],
    ["large", t("100M", "一亿")],
  ];
  const title = isL
    ? t("How many rows need <em>a second look?</em>", "有多少笔<em>要拿回来复核？</em>")
    : t("Same date and amount.<br><em>Same deposit?</em>", "同日同额，<em>就是同一笔吗？</em>");
  const names = isL
    ? {
        raw: t("Exact ID · all", "原始编号全收"),
        unique: t("Exact ID · unique", "原始编号双向唯一"),
        eager: t("All candidates", "候选全收"),
        hold: t("Hold repeats", "重复先留待核"),
        batch: t("Batch evidence", "加查批次"),
        residual: t("Plus amount", "再补金额规则"),
      }
    : {
        amount: t("All candidates", "候选全收"),
        unique: t("One-to-one", "双向唯一"),
        reference: t("Reference only", "仅完整参考号"),
        anchored: t("Reference then unique", "参考号后补唯一项"),
      };
  const cols = [
    t("Rule", "规则"),
    t("With a proposal", "有提议"),
    t("Entire set correct", "整组正确"),
    t("Partial only", "仅部分"),
    t("Group with bad link", "含无依据链接"),
    t("Held", "待核"),
    t("Bad links", "无依据链接"),
    t("Link precision", "链接精确率"),
  ];
  const line = (k, v) =>
    `<tr class="${v === b ? "focus" : ""}"><th scope="row">${names[k]}</th>${["covered", "complete", "incomplete", "wrong_groups", "held", "unsupported_links"].map((y) => `<td class="${(y === "wrong_groups" || y === "unsupported_links" || y === "incomplete") && v[y] > 0 ? "rust" : ""}">${fmt(v[y])}</td>`).join("")}<td>${v.unsupported_links === 0 ? "100%" : pct(v.supported_links, v.proposed_links, 6)}</td></tr>`;
  const queue = h.held - b.held;
  main.innerHTML =
    lead(
      t("Independent study · End Close RecBench v0.1.0", "独立实验 · End Close RecBench v0.1.0"),
      title,
      t(
        "Synthetic data only. Test a matching rule that refuses uncertain duplicates, then let a balanced payout header break a tie. The CSV tool uses a separate comparison.",
        "只用合成数据。先把无法确定的重复项交给人工，再比较用独立批次汇总辅助判断的结果。报表工具另用四列直接比对。",
      ),
    ) +
    `<div class="selectors row"><div class="row tabs">${menu.map(([id, txt]) => `<button data-tier="${id}" aria-pressed="${id === tier}">${txt}</button>`).join("")}</div><div class="row tabs">${[
      ["ledger", t("Ledger → lines", "账本 → 明细")],
      ["bank", t("Payout → deposit", "批次 → 银行")],
    ]
      .map(([id, txt]) => `<button data-kind="${id}" aria-pressed="${id === kind}">${txt}</button>`)
      .join("")}</div></div>
 <div class="stats">${stat(fmt(n), isL ? t("Ledger transactions", "账本记录") : t("Available payout headers", "可见批次"))}
 ${stat(fmt(queue), isL ? t("Fewer held vs holding repeats", "比搁置重复项少留") : t("Fewer held vs full reference", "比只用参考号少留"), "accent")}
 ${stat(fmt(b.complete - h.complete), t("More fully correct groups", "新增整组正确"))}
 ${stat(fmt(b.unsupported_links), t("Unsupported links in blue row", "蓝色行无依据链接"), b.unsupported_links ? "warn" : "")}</div>
 <div class="insight">${isL ? `<b>${t("Review queue −", "待核清单减少 ")}${pct(queue, h.held, 2)}</b><p>${t("The batch rule reduced the queue from " + fmt(h.held) + " to " + fmt(b.held) + ". Taking every candidate covered " + fmt(raw.covered - b.covered) + " more transactions but proposed " + fmt(raw.unsupported_links) + " unsupported links.", "批次规则让待核数从 " + fmt(h.held) + " 降到 " + fmt(b.held) + "。候选全收可以再覆盖 " + fmt(raw.covered - b.covered) + " 笔，但会带来 " + fmt(raw.unsupported_links) + " 条缺少依据的链接。")}</p>` : `<b>${t("A missing header stays out", "缺失批次表头另计")}</b><p>${t(fmt(b.omitted_truth) + " published links have no visible payout header. They are excluded here. Requiring a full reference left " + fmt(h.held) + " visible payouts unresolved.", fmt(b.omitted_truth) + " 条已知链接没有可见批次记录，未列入本表。只认完整参考号时，另外有 " + fmt(h.held) + " 个可见批次待核。")}</p>`}</div>
 <div class="tablewrap wide" tabindex="0"><table><thead><tr>${cols.map((x) => `<th scope="col">${x}</th>`).join("")}</tr></thead><tbody>${Object.entries(
   methods,
 )
   .map(([k, v]) => line(k, v))
   .join("")}</tbody></table></div>
 <p class="small">${t("Scroll the table sideways. Counts are separate per rule. A bad link disagrees with a recorded edge or is on an explicitly non-matchable item. Precision is supported links divided by all proposed links. Partial groups have valid links but miss at least one.", "表格可横向滚动，各规则独立计数。无依据链接包含与记录不符的链接，以及对明确不可判定项作出的链接。精确率按有依据的链接除以全部提议计算。仅部分表示已有链接正确，仍有漏项。")}</p>
 <div class="row actions"><button id="counts" class="solid">${t("All 292 aggregate rows ↓", "全部 292 行汇总 ↓")}</button>${ext(repo + "/blob/main/STUDY.md", t("Methods & replication", "规则与复算"))} ${ext(card, t("Data card", "数据卡"))}</div>
 <section class="lessons"><h2>${t("Three ways a perfect-looking score can fail", "高分容易掩盖的三件事")}</h2>
 ${[
   [
     t("Zero false links. 934 incomplete sets.", "零条错链，仍漏了 934 组。"),
     t(
       "The pilot recognized only two parts of some three-part captures without gross values. We fixed this on the small tier, then froze the rules for the two larger tiers. They share the same synthetic generator.",
       "试跑只认出了部分三段式扣款的前两段，恰好这些记录又没有总金额。只在小样本上改过规则，再固定到两档更大数据。三档来自同一合成生成器。",
     ),
   ],
   [
     t("One unsupported match.", "有一笔猜对也不算过。"),
     t(
       "At the largest scale the bank rule picked 3,594,606 recorded links. One had a non-matchable label. The rule matched the hidden choice but the evidence was insufficient.",
       "在最大一档，银行补配规则选中了 3,594,606 条记录中的真实链接，其中一笔被标记为不可判定。即使猜中隐藏答案，也算证据不足。",
     ),
   ],
   [
     t("A faulty batch pointer.", "批次标记本身可能错。"),
     t(
       "In a separate invented test, a batch ID on the wrong copy still satisfies the exact count and sum. The batch rule selects the wrong row. Never use these results to post or delete entries.",
       "在另造的反例里，批次编号被记在错误的副本上，金额和笔数仍对齐，规则会选错。请勿用这些分数自动入账或删账。",
     ),
   ],
 ]
   .map(([s, p]) => `<article><h3>${s}</h3><p>${p}</p></article>`)
   .join("")}</section>
 <p class="note">${t("Derived counts from End Close’s RecBench, CC BY 4.0. Independent scoring of two link tasks only. No official leaderboard, estimated hours saved or real-world accuracy. Source and changes in the study notes.", "汇总数来自 End Close 的 RecBench 数据，采用 CC BY 4.0。这里只独立核算两项关联任务，未参与官方排名，未估算节省工时和真实准确率。方法页列出来源与改动。")} ${ext("https://creativecommons.org/licenses/by/4.0/", "CC BY 4.0")}</p>`;
  for (const attr of ["tier", "kind"]) {
    all("[data-" + attr + "]").forEach(
      (bt) =>
        (bt.onclick = () => {
          const key = bt.dataset[attr];
          if (attr === "kind") kind = key;
          else tier = key;
          study();
          $("[data-" + attr + '="' + key + '"]').focus({ preventScroll: true });
        }),
    );
  }
  $("#counts").onclick = () => save("same-total-counts.csv", inputs.csv[2]);
}
window.addEventListener("hashchange", nav);
window.addEventListener("pagehide", () => {
  if (section === "check") {
    clearFiles();
    source = "empty";
    main.replaceChildren();
  }
});
window.addEventListener("pageshow", (e) => {
  if (e.persisted) nav();
});
nav();
