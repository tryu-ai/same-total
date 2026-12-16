"use strict";
(() => {
  const zh = document.documentElement.lang.startsWith("zh");
  const msg = (en, ch) => zh ? ch : en;
  const $ = id => document.getElementById(id);
  const all = s => document.querySelectorAll(s);
  const number = n => n.toLocaleString("en-US");
  function el(tag, value, cls) {
    const e = document.createElement(tag);
    if (value !== undefined) e.textContent = value;
    if (cls) e.className = cls;
    return e;
  }
  function draw() {
    const n = Number($("shift").value);
    const count = k => k === 0 ? "0" : msg((k / 10) + "M", number(10 * k) + " 万");
    const a = 300 + 23 * n;
    const usd = v => "$" + (v / 100).toFixed(2);
    $("da").textContent = usd(a);
    $("db").textContent = usd(4750 - a);
    $("bar").style.width = (a / 47.5) + "%";
    $("writes").textContent = count(n);
    $("shift").setAttribute("aria-valuetext", count(n) + msg(" writes to A", "归甲写入"));
    const pair = (r, w) => msg(count(r) + " read · " + count(w) + " written",
      "读 " + count(r) + " · 写 " + count(w));
    $("breakA").textContent = pair(150 - n, n);
    $("breakB").textContent = pair(350 + n, 150 - n);
    all("[data-x]").forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.x === n)));
  }
  $("shift").addEventListener("input", draw);
  all("[data-x]").forEach(b => b.addEventListener("click", () => {
    $("shift").value = b.dataset.x;
    draw();
  }));
  draw();

  const labels = msg(["Total only", "+ Uncached", "+ Reads", "+ Output"],
                     ["只知总量", "+ 未命中输入", "+ 缓存读取", "+ 输出"]);
  const desc = msg([
    "Reads won 10 of 16 weeks. Leaving out any one week still put reads first overall. Tracking output alone moved more than the total-only split in two weeks.",
    "With cheaper output, reads won 14 of 16 weeks. Charging reads exactly left less than 0.55% of the simulated bill to reassign.",
    "Uncached input won eight weeks. Reads won seven, yet won overall because the weeks have different costs and margins.",
    "When a read and a fresh input cost the same, recording output alone determines every modeled share.",
    "At one price per token, a simple split by total volume matches the full replay. No extra counter is needed."
  ], [
    "读取量在 16 周中有 10 周最优。去掉任意一周，合计结果仍是读取量最优。有两周只补输出量，反而比只用总量偏差大。",
    "调低输出价格后，读取量有 14 周最优。把读取单独计费，需重新分配的模拟费用不到 0.55%。",
    "未命中输入赢了 8 周，缓存读取赢了 7 周。但各周金额和优势大小不同，合计后读取仍更接近完整结果。",
    "当缓存读取和新输入同价，只补输出量就能把每个项目的模拟费用算准。",
    "所有 token 同价时，按总量平摊就与逐项复算一致，不必多记一项。"
  ]);
  function graph() {
    const i = Number($("plan").value);
    const data = replay.prices_uro[i];
    const shares = replay.columns.map(k => +data.moved_pct[k]);
    const largest = Math.max(.001, ...shares);
    const pct = x => x === 0 ? "0%" : (x < .005 ? "<0.01%" : x.toFixed(2) + "%");
    $("insight").textContent = desc[i];
    $("columns").replaceChildren(...shares.map((v, j) => {
      const row = el("div", undefined, "metric");
      const strip = el("span", undefined, "scale");
      const bar = el("i");
      bar.style.width = (100 * v / largest) + "%";
      if (v === Math.min(...shares)) row.classList.add("best");
      strip.append(bar);
      row.append(el("span", labels[j]), strip, el("b", pct(v)));
      return row;
    }));
    $("weekly").replaceChildren(...Object.keys(replay.by_week).map((date, j) => {
      const tr = el("tr");
      const th = el("th", date.slice(5, 10)); th.scope = "row";
      tr.append(th, ...data.weekly_pct[j].map(v => el("td", pct(+v))));
      return tr;
    }));
  }
  $("plan").addEventListener("change", graph);
  graph();

  let groups = [], pick = 0, request = 0, undoPoint = null;
  const tally = $("amounts");
  const box = $("report");
  function notice(text, bad = false) {
    $("status").classList.toggle("error", bad);
    $("status").textContent = text;
  }
  function invalidate(text) {
    ++request;
    groups = [];
    undoPoint = null;
    $("undo").hidden = true;
    $("step").hidden = true;
    $("one").value = "";
    $("need").textContent = "";
    $("stepmsg").textContent = "";
    $("printproof").replaceChildren();
    box.hidden = true;
    for (const id of ["pool", "amounts", "advice", "witnesses", "billlabel"]) $(id).replaceChildren();
    for (const b of all("[data-case]")) b.setAttribute("aria-pressed", "false");
    notice(text);
  }
  const changed = msg("Data changed. Check the split again.", "数据已改动，请重新核对。");
  for (const id of ["bill", "teams"]) {
    $(id).addEventListener("input", () => invalidate(changed));
    const entry = $(id + "File");
    entry.addEventListener("change", async () => {
      const f = entry.files[0]; entry.value = "";
      if (!f) return;
      invalidate(msg("Reading locally…", "正在本地读取…"));
      $(id).value = "";
      const turn = request;
      try {
        if (f.size > 4500000) throw RangeError();
        const text = new TextDecoder("utf-8", {fatal: true}).decode(await f.arrayBuffer());
        if (turn !== request) return;
        if (text.length > 1500000 || text.includes("\x00")) throw RangeError();
        $(id).value = text;
        notice(changed);
      } catch {
        if (turn === request) notice(msg("Use a smaller UTF-8 CSV.", "请检查文件大小和 UTF-8 编码。"), true);
      }
    });
  }
  for (const b of all("[data-file]")) b.addEventListener("click", () => $(b.dataset.file + "File").click());
  $("clear").addEventListener("click", () => {
    $("bill").value = ""; $("teams").value = "";
    invalidate(msg("Cleared.", "输入与计算结果已清空。"));
    $("bill").focus();
  });

  function group() { return groups[Number($("pool").value)]; }
  function money(g, n, d = g.denominator) {
    if (!n) return "0.00";
    if (n * OneBill.scale % d === 0n) {
      const f = OneBill.format(n, d, 12).replace(/(\.\d\d\d*?)0+$/, "$1");
      return f.replace(/\B(?=(\d{3})+\.)/g, ",");
    }
    for (const places of [2, 4, 6, 9, 12]) {
      const f = OneBill.format(n, d, places);
      if (!/^0\.0+$/.test(f)) return f.replace(/\B(?=(\d{3})+\.)/g, ",");
    }
    return "<0.000000000001";
  }
  function upper(g, amount) {
    // The text says "at most". Round this very particular number outwards.
    const stepped = (amount * OneBill.scale + g.denominator - 1n) / g.denominator;
    return OneBill.format(stepped, OneBill.scale, 12).replace(/(\.\d\d\d*?)0+$/, "$1");
  }
  function panel(g, top, selected) {
    const {matrix, costs} = g.endpoint(selected, top, true);
    const wrap = el("div", undefined, "proof");
    const name = g.teams[selected].name;
    const title = msg(name + (top ? " · highest" : " · lowest"), name + (top ? " · 最高" : " · 最低"));
    wrap.append(el("h4", title + " · " + g.currency + " " + money(g, costs[selected])));
    const scroll = el("div", undefined, "scroll");
    scroll.tabIndex = 0;
    scroll.setAttribute("role", "region");
    scroll.setAttribute("aria-label", title);
    const tab = el("table"), cols = tab.createTHead().insertRow();
    for (const x of [msg("Team", "团队"), ...g.bills.map(b => b.name), g.currency]) {
      const th = el("th", x); th.scope = "col"; cols.append(th);
    }
    const body = tab.createTBody();
    g.teams.forEach((t, i) => {
      const row = body.insertRow();
      if (i === selected) row.className = "focusline";
      const th = el("th", t.name); th.scope = "row"; row.append(th);
      for (let j = 0; j < matrix[i].length; j++) {
        const td = row.insertCell();
        if (t.fixed[j] !== null) {
          td.append(el("span", "• ", "pin"), el("span", msg("fixed ", "已知 "), "sr"));
        }
        td.append(document.createTextNode(number(matrix[i][j])));
      }
      row.insertCell().textContent = money(g, costs[i]);
    });
    const last = tab.createTFoot().insertRow(), head = el("th", msg("Sum", "合计"));
    head.scope = "row"; last.append(head);
    for (const b of g.bills) last.insertCell().textContent = number(b.count);
    last.insertCell().textContent = money(g, g.amount);
    scroll.append(tab); wrap.append(scroll);
    return wrap;
  }
  function choose(row) {
    pick = row.i;
    const g = group(), t = g.teams[pick];
    const n = x => g.currency + " " + money(g, x);
    $("one").value = "";
    $("stepmsg").textContent = "";
    $("step").hidden = !row.next;
    $("need").textContent = "";
    all("#amounts button").forEach(b => {
      const selected = Number(b.value) === pick;
      b.setAttribute("aria-pressed", String(selected));
      b.closest("tr").classList.toggle("focusline", selected);
    });
    let title = "", reason = "";
    if (row.width === 0n) {
      title = msg(t.name + " has one possible cost under these assumptions.",
          t.name + " 的费用在以上假设下已确定。");
      reason = msg("Different mixes may still produce the same amount. Check the assumptions before using this number.",
          "不同用量组合仍可能得到同一金额。实际采用前请核对分组假设。");
    } else if (row.next) {
      const s = row.next, id = g.bills[s.j].name;
      $("need").textContent = t.name + " · " + id;
      title = msg("Record " + id + " for " + t.name + ".", "建议补记 " + t.name + " 的 " + id + " 用量。");
      reason = msg("The current gap is " + n(row.width) + ". ",
                   "当前上下界相差 " + n(row.width) + "。");
      reason += s.after === 0n ? msg("One valid count would pin down this team's cost.",
          "补齐这一格有效读数，就能确定这个团队的费用。") :
        msg("Whatever the valid reading, the remaining gap is at most " + g.currency + " " + upper(g, s.after) + ".",
            "无论实际读数是多少，只要与总量相符，剩余差距最多 " + g.currency + " " + upper(g, s.after) + "。");
      if (s.constrained && s.after) reason += msg(" This upper bound is conservative.", " 这里使用保守上界。");
      reason += msg(" Add its observed count below.", " 可在下方补入实际读数。");
    } else {
      title = msg("One more count may still leave the full gap.", "再补一项，仍可能无法缩小差距。");
      reason = msg("We cannot guarantee an improvement from one cell. Record a complete split or separate the pool.",
          "当前算法无法保证补一格就会有效。建议保留完整明细或缩小分组。");
    }
    $("advice").replaceChildren(el("strong", title), el("span", reason));
    $("witnesses").replaceChildren(panel(g, false, pick), panel(g, true, pick));
    const l = g.endpoint(pick, false), h = g.endpoint(pick, true);
    $("printproof").replaceChildren(
      el("h4", t.name + " · " + n(l.cost) + " → " + n(h.cost)), ...g.bills.map((b, j) =>
        el("p", b.name + " · " + number(l.values[j]) + " → " + number(h.values[j])
          + (t.fixed[j] !== null ? " •" : "") + " / " + number(b.count) + " tokens · " + n(g.price[j] * b.count))));
  }
  function render(restore = null) {
    const g = group();
    $("billlabel").textContent = g.currency + " " + money(g, g.amount) + " · " + number(g.total) + " tokens";
    tally.replaceChildren();
    for (const v of g.results) {
      const tr = tally.insertRow();
      const t = g.teams[v.i], header = el("th"), b = el("button", t.name);
      header.scope = "row"; b.value = v.i; b.addEventListener("click", () => choose(v));
      header.append(b); tr.append(header);
      tr.insertCell().textContent = number(t.count);
      tr.insertCell().textContent = money(g, v.proRata, g.denominator * g.total);
      for (const z of [v.low, v.high, v.width]) tr.insertCell().textContent = money(g, z);
    }
    choose(g.results.find(v => v.i === restore) || g.results[0]);
  }
  function check(focus = true) {
    ++request;
    box.hidden = true;
    try {
      groups = OneBill.audit($("bill").value, $("teams").value);
      $("pool").replaceChildren(...groups.map((g, i) => new Option(g.id, String(i))));
      $("pool").selectedIndex = 0;
      box.hidden = false;
      render();
      const c = groups.length;
      notice(msg("Token totals match in " + c + (c === 1 ? " pool." : " pools.") + " Verify scope and rates.",
        c + " 组用量均能对齐。请再确认范围和单价口径。"));
      if (focus) $("result-h").focus();
    } catch (e) {
      invalidate("");
      notice(e.zh ? msg(e.message, e.zh) : msg("Check the two CSVs and try again.", "请核对两张 CSV 后重试。"), true);
      if (!e.zh) throw e;
    }
  }
  function replaceTeam(text, row) {
    const data = OneBill.audit($("bill").value, text);
    const oldPool = Number($("pool").value);
    groups = data;
    $("teams").value = text;
    $("pool").value = String(oldPool);
    for (const b of all("[data-case]")) b.setAttribute("aria-pressed", "false");
    render(row);
  }
  function add() {
    const g = group();
    const t = g.teams[pick];
    const next = g.results.find(r => r.i === pick).next;
    if (!next) return;
    const input = $("one").value.trim();
    if (!/^(?:0|[1-9][0-9]{0,17})$/.test(input)) {
      $("stepmsg").textContent = msg("Enter a whole count without separators.", "请输入不带分隔符的非负整数。");
      $("one").focus();
      return;
    }
    const before = $("teams").value;
    const lines = before.trim().split(/\r?\n/).map(row =>
      row.split(",").map(k => k.trim().replace(/^"|"$/g, "").trim()));
    const m = g.bills[next.j].name;
    let j = lines[0].indexOf(m);
    if (j === -1) {
      j = lines[0].length;
      lines.forEach(r => r.push(""));
      lines[0][j] = m;
    }
    const target = lines.find(r => r[0] === g.id && r[1] === t.name);
    target[j] = input;
    const prior = {before, pool: $("pool").value, index: pick};
    try {
      replaceTeam(lines.map(r => r.join(",")).join("\n"), pick);
    } catch (e) {
      if (!e.zh) throw e;
      $("stepmsg").textContent = msg(e.message + " No change made.", e.zh + " 原表保持不变。");
      $("one").focus();
      return;
    }
    undoPoint = prior;
    $("undo").hidden = false;
    $("undo").focus({preventScroll: true});
    $("stepmsg").textContent = msg("Reading added. B and both tables updated.", "读数已填入 B 表，两个方案已更新。");
  }
  $("add").addEventListener("click", add);
  $("one").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); add(); } });
  $("undo").addEventListener("click", () => {
    if (!undoPoint) return;
    $("pool").value = undoPoint.pool;
    replaceTeam(undoPoint.before, undoPoint.index);
    undoPoint = null;
    $("undo").hidden = true;
    $("stepmsg").textContent = msg("Restored the previous readings.", "已恢复上次补记前的读数。");
    $("one").focus({preventScroll: true});
  });
  $("pool").addEventListener("change", () => render());
  $("go").addEventListener("click", () => check());
  function example(b) {
    invalidate("");
    const k = b.dataset.case;
    $("bill").value = k === "mixed" ? samples.mixedBill : samples.bill;
    $("teams").value = k === "mixed" ? samples.mixedTeams :
      k === "detail" ? samples.detail : k === "gap" ? samples.teams.replace("50000000", "49999999") : samples.teams;
    all("[data-case]").forEach(t => t.setAttribute("aria-pressed", String(t === b)));
    check(false);
  }
  all("[data-case]").forEach(b => b.addEventListener("click", () => example(b)));
  function download(text, mime, name) {
    const a = el("a");
    a.download = name;
    a.href = URL.createObjectURL(new Blob([text], {type: mime}));
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 45000);
  }
  $("totals").addEventListener("click", () => download("\uFEFF" + BillReport.table(groups), "text/csv;charset=utf-8", "ranges.csv"));
  $("proof").addEventListener("click", () => download(JSON.stringify(BillReport.witness(group(), pick), null, 2) + "\n", "application/json", "two-splits.json"));
  $("print").addEventListener("click", () => window.print());
  if (location.protocol === "file:") $("offline").hidden = true;
  example(document.querySelector("[data-case=base]"));
})();
