"use strict";
(() => {
  const $ = (id) => document.getElementById(id);
  const all = (q) => [...document.querySelectorAll(q)];
  const zh = document.documentElement.lang.startsWith("zh"),
    t = (a, b) => (zh ? b : a);
  const fmt = (x, d = 2) =>
    Math.abs(x).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const val = (x, d = 2, sign = false) => {
    if (!Number.isFinite(x)) return "—";
    const v = Math.abs(x) > 0 && Math.abs(x) < 10 ** -d ? "<" + fmt(10 ** -d, d) : fmt(x, d);
    return (x < 0 ? "−" : sign && x > 0 ? "+" : "") + v;
  };
  const signed = (x) => val(x, 2, true);
  const between = (l, h) => `${val(l)} … ${val(h)}`;
  const link = (k, s) => `<a href="#${k}" data-link="${k}" class="next">${s} →</a>`;
  const row = (a, b, em = false) =>
    `<div class="item${em ? " strong" : ""}"><dt>${a}</dt><dd>${b}</dd></div>`;
  const rows = (...pairs) => `<dl>${pairs.map((x) => row(...x)).join("")}</dl>`;
  const note = (s) => `<p class="note">${s}</p>`;
  const highlight = (label, n, label2, theme = "blue") =>
    `<div class="result ${theme}"><p>${label}</p><strong class="${n.length >= 12 ? "tight" : ""}">${n}</strong><p>${label2}</p></div>`;
  const status = (id, ex) => {
    $("state-" + id).textContent = ex ? t("Example", "示例") : t("Edited", "已修改");
  };
  const empty = (k, msg) => {
    $("r-" + k).innerHTML =
      `<p class="placeholder">${t("No result yet", "暂不计算")}</p>${note(msg)}`;
  };
  const message = (id, s = "") => {
    const el = $("err-" + id);
    el.textContent = s;
    el.hidden = !s;
  };
  const states = ["fees", "bill", "split"];
  const verify = ["assignment", "complete", "costs", "stable"];
  const nums = (k) =>
    Object.fromEntries(Object.keys(Recheck.fields[k]).map((f) => [f, $(f).value]));
  const same = (a, b) => Object.keys(a).every((k) => a[k] === b[k]);
  let saved = null,
    mode = "fees",
    touched = false,
    splitDemo = true,
    blank = false;
  const keyList =
    "rate cap orders gross refunds margin variable fixed ops share tn ts td cn cs cd plan future extra".split(
      " ",
    );
  function fees() {
    const basis = $("post").checked ? "net" : "gross";
    const source = $("orders").value;
    status(
      "fees",
      source === Charges.example && $("rate").value === "3.5" && $("cap").value === "0",
    );
    const x = Charges.review(source, $("rate").value, $("cap").value, basis);
    $("rows").replaceChildren();
    saved = null;
    $("use").disabled = $("export").disabled = true;
    const metric = x.error === "spec",
      badsource = x.error && !metric;
    for (const key of ["rate", "cap"]) $(key).setAttribute("aria-invalid", String(metric));
    $("orders").setAttribute("aria-invalid", String(Boolean(badsource)));
    if (x.error) {
      const msg =
        x.error === "line"
          ? t(
              `Check row ${x.row}. Use three nonnegative numbers with up to two decimals. Refund ≤ sale.`,
              `第 ${x.row} 行有误。每行三个非负数字，最多两位小数。退款不能超过同笔销售额。`,
            )
          : metric
            ? t(
                "Check the rate (0 to 100) and cap (0 or higher). Two decimals at most.",
                "请核对分成比例（0 至 100）与封顶金额（不小于 0），最多两位小数。",
              )
            : t(
                "Check the size. Enter 1 to 20,000 rows, up to 1 million characters and 1 billion per total.",
                "请填 1 至 2 万行，最多 100 万字符，每项合计不超过 10 亿。",
              );
      message("fees", blank ? "" : msg);
      empty(
        "fees",
        blank
          ? t("Enter a rule and three amounts per row.", "请输入计费规则，每行填三个金额。")
          : msg,
      );
      return;
    }
    message("fees");
    saved = x;
    $("use").disabled = false;
    $("export").disabled = !x.diffs.length;
    const equal = x.gap === 0,
      hits = x.diffs.length;
    $("r-fees").innerHTML =
      highlight(
        equal ? t("Totals match", "两边合计一致") : t("Billed minus formula", "实收减公式应收"),
        equal ? val(x.variable) : signed(x.gap),
        hits
          ? t(`${hits} of ${x.total} rows differ`, `${x.total} 笔中有 ${hits} 笔与公式不符`)
          : t("All supplied rows match the rule", "已输入的每笔都符合公式"),
        hits ? "warm" : "green",
      ) +
      rows(
        [t("Billed commission", "实收分成"), val(x.variable)],
        [
          basis === "net"
            ? t("After-refund formula", "退款后公式应收")
            : t("Before-refund formula", "退款前公式应收"),
          val(x.expected),
        ],
        [t("Above formula", "高于公式的金额合计"), val(x.above)],
        [t("Below formula", "低于公式的金额合计"), val(x.below)],
        [t("Net difference", "合计差异"), signed(x.gap), true],
      ) +
      note(
        equal && hits
          ? t(
              "Higher and lower charges cancel out. Check individual rows.",
              "多收和少收刚好抵消了。请逐行核实。",
            )
          : t(
              "A match cannot establish which orders should count or which were incremental.",
              "公式只能核算金额。订单是否该计入、是否新增，仍需分别验证。",
            ),
      );
    if (!hits) return;
    const headings = zh
      ? ["行号", "实收", "公式应收", "差异"]
      : ["Row", "Billed", "Formula", "Gap"];
    $("rows").innerHTML = `<div class="tinytable"><h3>${t("Rows to check", "需要复核的行")}</h3>
       <table><thead><tr>${headings.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead>
       <tbody>${x.diffs
         .slice(0, 8)
         .map(
           (r) =>
             `<tr><th scope="row">${r.row}</th><td>${val(r.actual / 100)}</td><td>${val(r.expected / 100)}</td><td>${signed(r.gap / 100)}</td></tr>`,
         )
         .join("")}</tbody>
       </table>${hits > 8 ? note(t("Showing eight rows. The CSV includes all differences.", "只预览前八笔。CSV 包含全部差异。")) : ""}</div>`;
  }
  function summary(k) {
    const values = nums(k);
    const checks = Object.fromEntries(verify.map((f) => [f, $(f).checked]));
    const out = Recheck.calculate(k, values, checks);
    const demo = k === "split" ? splitDemo : same(values, Recheck.presets.bill);
    status(k, demo);
    for (const f of Object.keys(values))
      $(f).setAttribute("aria-invalid", String(Boolean(out.bad?.includes(f))));
    if (out.bad) {
      if (k === "bill") all("#shares button").forEach((b) => b.removeAttribute("aria-pressed"));
      const labels = out.bad
        .map((f) => $(f).closest("label").firstElementChild.textContent)
        .join(zh ? "、" : ", ");
      const issue =
        k === "bill"
          ? t(
              "Use nonnegative amounts, a margin of 0.01–100%, a share of 0–100% and refunds up to sales. At most two decimals.",
              "金额非负，贡献率 0.01 至 100%，新增比例 0 至 100%，退款不超过销售额。最多两位小数。",
            )
          : t(
              "Use positive whole counts, a planned share of 0.01–99.99% and nonnegative SDs. Up to six decimals for SDs and two for other amounts.",
              "人数为正整数。计划比例 0.01 至 99.99%，标准差非负。标准差最多六位小数，其余金额两位。",
            );
      const msg = t(`Check ${labels}. ${issue}`, `请检查${labels}。${issue}`);
      message(k, blank ? "" : msg);
      empty(k, blank ? t("Enter the inputs to calculate.", "请填入数字。") : issue);
      return;
    }
    message(k);
    if (k === "bill") receipt(out.result, out.values);
    else report(out.result, out.values);
  }
  function receipt(r, v) {
    const pct = r.cut === null ? "—" : r.short ? ">100%" : fmt(r.cut) + "%";
    const quiet = r.sales === 0;
    const tail = quiet
      ? t("No retained attributed sales to divide by.", "没有可作分母的归因净销售额。")
      : r.short
        ? t("Even 100% would fall short in this scenario.", "即使全部属于新增，在此口径下仍不够。")
        : t("of retained attributed sales must be new", "扣退款后，至少这部分销售额需要是新增的");
    const need = r.sales > 0 && r.fraction <= 1 ? 100 * r.fraction : null;
    const at = v.share;
    const meter = quiet
      ? ""
      : `<div class="meter" aria-hidden="true"><div style="width:${at}%"></div>${need !== null ? `<i style="left:${need}%"></i>` : ""}</div>`;
    const label =
      r.net > 0
        ? t("Surplus", "结余")
        : r.net === 0
          ? t("Break-even", "正好覆盖")
          : t("Shortfall", "缺口");
    $("r-bill").innerHTML =
      highlight(
        t("Break-even share", "回本所需新增比例"),
        pct,
        tail,
        r.short || quiet ? "warm" : "blue",
      ) +
      meter +
      rows(
        [t("Retained sales", "归因净销售额"), val(r.sales)],
        [t("Costs to cover", "需覆盖的成本"), val(r.fees)],
        [t("New sales required", "所需新增销售额"), val(r.need)],
        [t(`Contribution at ${at}%`, `按 ${at}% 新增的贡献`), val(r.keep)],
        [label, signed(r.net), true],
        [
          t("Subscription ceiling", "能承担的订阅费上限"),
          r.max === null ? t("None feasible", "免订阅费也不够") : val(r.max),
        ],
      ) +
      note(
        t(
          "Hypothesis only. The bar shows your assumed share. A tick marks break-even when reachable.",
          "这是假设。色条表示你设定的新增比例，可以回本时竖线标出回本点。",
        ),
      ) +
      link("split", t("Check an experiment", "有随机对照，继续算"));
    all("#shares button").forEach((b) =>
      b.setAttribute("aria-pressed", String(Number(b.dataset.number) === at)),
    );
  }

  function report(r, v) {
    const err = {
      assignment: t("Verify independent random assignment.", "核实独立随机分配。"),
      complete: t("Keep everyone assigned and settle refunds.", "补齐所有分配对象，结清退款。"),
      costs: t("Check costs in both arms, without duplication.", "核实两组成本，避免重复。"),
      stable: t(
        "Check the analysis plan, event count, tails and population mix.",
        "核实分析计划、事件数、极端值和人群构成。",
      ),
      small: t("An observed or expected group is under 500.", "有组实际或期望人数不足 500。"),
      variation: t("Zero spread needs investigation.", "标准差为零，请核实口径。"),
      ratio: t(
        "Unexpected group sizes. Check logging and allocation before analyzing.",
        "分配比例异常，先查分流与记录。",
      ),
    };
    const diag = rows(
      [t("Planned vs observed", "计划 / 实际启用占比"), `${v.plan}% / ${fmt(r.observed)}%`],
      [t("Allocation χ²", "分配比例 χ²"), val(r.score, 3)],
    );
    if (r.errors.length) {
      $("r-split").innerHTML =
        `<p class="placeholder">${t("Hold the estimate", "先不下结论")}</p>${diag}<ul class="problems">${r.errors.map((e) => `<li>${err[e]}</li>`).join("")}</ul>` +
        note(
          t(
            "No estimate until every check passes. Do not discard observations to make the split fit.",
            "核实完再估算。不要通过删记录配平。",
          ),
        );
      return;
    }
    const [line, tone] = {
      above: [t("Interval above zero", "区间在零以上"), "green"],
      below: [t("Interval below zero", "区间在零以下"), "warm"],
      across: [t("Interval includes zero", "区间包含零，盈亏未定"), "blue"],
    }[r.status];
    $("r-split").innerHTML =
      highlight(t("Projected net change", "假设下期净增"), signed(r.est), line, tone) +
      rows(
        [
          t("Per assigned unit · on / off", "人均净贡献 · 启用 / 对照"),
          `${val(r.tm, 4)} / ${val(r.cm, 4)}`,
        ],
        [t("Mean difference", "人均差"), val(r.delta, 4, true)],
        [t("Approx. 95% interval", "近似 95% 区间"), between(r.lo, r.hi), true],
        [
          t("Fee ceiling · estimate", "固定费上限 · 点估计"),
          r.room === null ? t("None feasible", "零固定费也不够") : val(r.room),
        ],
      ) +
      diag +
      note(
        t(
          "For the planned volume, holding mix and costs constant. The range reflects uncertainty in the estimated mean only.",
          "按所填下期人数推算，假设客群和成本不变。区间只反映对均值的估计误差。",
        ),
      );
  }
  function start(k, write = true) {
    blank = false;
    if (k === "bill") $("from-fees").hidden = true;
    if (k === "fees") {
      $("orders").value = Charges.example;
      $("pre").checked = true;
      $("rate").value = "3.5";
      $("cap").value = "0";
      if (write) fees();
    } else {
      for (const [f, v] of Object.entries(Recheck.presets[k])) $(f).value = v;
      if (k === "split") {
        verify.forEach((f) => ($(f).checked = true));
        splitDemo = true;
        touched = false;
      }
      if (write) summary(k);
    }
  }
  function activate(next, focus = false) {
    mode = states.includes(next) ? next : "fees";
    for (const k of states) $("p-" + k).hidden = k !== mode;
    for (const a of all("nav a")) {
      if (a.dataset.link === mode) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    $("lang").hash = mode;
    if (focus) $("h-" + mode).focus({ preventScroll: true });
    window.requestAnimationFrame(refresh);
  }
  for (const k of states) {
    start(k);
    $("p-" + k).addEventListener("input", (e) => {
      blank = false;
      if (k === "fees") fees();
      else {
        if (k === "split") {
          if (!verify.includes(e.target.id) && !touched) {
            verify.forEach((f) => ($(f).checked = false));
            touched = true;
          }
          splitDemo = false;
        }
        summary(k);
      }
    });
  }
  all(".reset").forEach((b) => b.addEventListener("click", () => start(b.dataset.kind)));
  for (const button of all("#shares button"))
    button.addEventListener("click", () => {
      blank = false;
      $("share").value = button.dataset.number;
      summary("bill");
    });
  function mock(quiet) {
    start("split", false);
    if (quiet) {
      $("td").value = "1.10";
      $("cd").value = "1.20";
    }
    summary("split");
  }
  $("loud").addEventListener("click", () => mock(false));
  $("quiet").addEventListener("click", () => mock(true));
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-link]");
    if (a && !e.ctrlKey && !e.metaKey && !e.altKey && !e.shiftKey) {
      if (a.dataset.link === location.hash.slice(1)) activate(a.dataset.link, true);
    }
  });
  window.addEventListener("hashchange", () => activate(location.hash.slice(1), true));
  $("use").addEventListener("click", () => {
    if (!saved) return;
    const genuine =
      $("orders").value !== Charges.example || $("rate").value !== "3.5" || $("cap").value !== "0";
    if (genuine) {
      for (const key of ["share", "margin", "ops", "fixed"]) $(key).value = "";
      all("#shares button").forEach((b) => b.removeAttribute("aria-pressed"));
    }
    for (const k of ["gross", "refunds", "variable"]) $(k).value = saved[k].toFixed(2);
    summary("bill");
    $("from-fees").hidden = false;
    location.hash = "bill";
    document.querySelector("nav").scrollIntoView({ block: "start" });
  });
  $("export").addEventListener("click", () => {
    if (!saved || !saved.diffs.length) return;
    const a = document.createElement("a");
    const u = URL.createObjectURL(
      new Blob([Charges.rows(saved)], { type: "text/csv;charset=utf-8" }),
    );
    a.href = u;
    a.download = "fee-differences.csv";
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(u), 5000);
  });
  $("wipe").addEventListener("click", () => {
    blank = true;
    touched = true;
    splitDemo = false;
    for (const k of keyList) $(k).value = "";
    $("pre").checked = true;
    verify.forEach((k) => ($(k).checked = false));
    $("from-fees").hidden = true;
    all("#shares button").forEach((b) => b.removeAttribute("aria-pressed"));
    fees();
    summary("bill");
    summary("split");
    activate(mode, true);
  });
  $("print").addEventListener("click", () => window.print());
  activate(location.hash.slice(1));
  const back = $("back");
  let frame;
  function refresh() {
    frame = 0;
    const card = $("r-" + mode);
    const result = card.querySelector(".result");
    const visible =
      window.innerWidth <= 830 &&
      card.getBoundingClientRect().bottom < 45 &&
      $("p-" + mode).getBoundingClientRect().bottom > 80;
    back.hidden = !visible;
    if (!visible) return;
    const line = result
      ? mode === "fees"
        ? result.lastElementChild.textContent
        : mode === "bill"
          ? card.querySelector(".item.strong").innerText.replace(/\s+/g, " ")
          : result.lastElementChild.textContent
      : card.firstElementChild?.textContent;
    back.textContent = t("↑ Result  ·  ", "↑ 看结果  ·  ") + line;
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(refresh);
  }
  back.addEventListener("click", () => {
    $("r-" + mode).scrollIntoView({ block: "start" });
    $("h-" + mode).focus({ preventScroll: true });
  });
  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule);
  for (const k of states) new MutationObserver(schedule).observe($("r-" + k), { childList: true });
  document.documentElement.classList.add("running");
})();
