(() => {
  "use strict";
  const zh = document.documentElement.lang.startsWith("zh"),
    w = (a, b) => (zh ? b : a);
  const $ = (k) => document.getElementById(k),
    put = (k, x) => {
      $(k).textContent = x;
    };
  const comma = (x) => x.toLocaleString("en-US");
  const cooked = weeks.map(([, r]) => Meter.plan(r.map((b) => b.map(BigInt))));
  function fixed(n, d, places = 2, group = true) {
    if (d === 0n) return "—";
    const scale = 10n ** BigInt(places),
      a = n < 0n ? -n : n;
    const r = (a * scale * 2n + d) / (2n * d);
    const body =
      (group ? comma(r / scale) : String(r / scale)) +
      (places ? "." + (r % scale).toString().padStart(places, "0") : "");
    return (n < 0n && r > 0n ? "−" : "") + body;
  }
  function change(n, d) {
    if (d <= 0n) return "—";
    if (n === d) return "0.00%";
    const mag = fixed((n > d ? n - d : d - n) * 100n, d);
    return (n < d ? "−" : "+") + (mag === "0.00" ? "<0.005" : mag) + "%";
  }
  function yen(ticks, den = 1n, precision = 0) {
    const d = den * 10000000n;
    if (ticks === 0n) return "¥0";
    const places = precision === null ? (ticks < d ? 7 : ticks < d * 100n ? 4 : 2) : precision;
    const amount = fixed(ticks, d, places);
    if (places && ticks > 0n && amount === fixed(0n, d, places))
      return "<¥" + fixed(1n, 10n ** BigInt(places), places);
    return "¥" + amount;
  }
  function mustPay(e) {
    if (e.minLong === e.maxLong) {
      if (e.hits === 0n)
        return w(
          "No simulated hits. Every input token pays the normal rate.",
          "没有命中。所有输入都按原价计算。",
        );
      return w("The totals leave only one possible split.", "给定这些总数，分档命中数量已确定。");
    }
    if (e.threshold > e.maxLong)
      return w(
        "Even filling long inputs first leaves the replacement more expensive.",
        "即使优先分给长输入，换型后仍会更贵。",
      );
    if (e.threshold === e.minLong)
      return w(
        "Every split in this range keeps costs at or below the old total.",
        "在这个区间内，所有分法都不会使费用上涨。",
      );
    const pct = fixed(e.threshold * 100n, e.hits) + "%";
    return w(
      `At least ${comma(e.threshold)} hits must be on inputs over 256,000 to avoid a higher cost. That is about ${pct} of all hits.`,
      `要让费用不涨，至少 ${comma(e.threshold)} 个命中要来自长输入，约占全部命中的 ${pct}。`,
    );
  }
  function paintCache() {
    const pct = BigInt($("hitPct").value);
    put("hitOut", pct + "%");
    const e = Meter.weekly(cooked, pct);
    const y = Number(e.worst - e.base) / Number(e.base),
      z = Number(e.best - e.base) / Number(e.base);
    const bound = Math.max(Math.abs(y), Math.abs(z), 0.005);
    for (const [t, bar, x, d] of [
      ["dear", "barHigh", e.worst, y],
      ["cheap", "barLow", e.best, z],
    ]) {
      put(t, change(x, e.base));
      const color = x === e.base ? "#f7f6f0" : x > e.base ? "#ffb291" : "#ccef94";
      $(t).style.color = color;
      $(bar).setAttribute("stroke", color);
      $(bar).setAttribute("x2", String(240 + (182 * d) / bound));
    }
    put("question", mustPay(e));
  }
  $("hitPct").addEventListener("input", paintCache);
  $("resetHits").onclick = () => {
    $("hitPct").value = "20";
    paintCache();
  };
  function select(key, value) {
    for (const b of document.querySelectorAll("[data-" + key + "]"))
      b.setAttribute("aria-pressed", String(b.dataset[key] === value));
  }
  function tone(node, x, y) {
    node.classList.toggle("up", x > y);
    node.classList.toggle("down", x < y);
  }
  function renderWeeks(pay) {
    select("pay", String(pay));
    let ao = 0n,
      an = 0n,
      ro = 0n,
      rn = 0n,
      flip = 0;
    cooked.forEach((t, j) => {
      const q = Meter.discount(t, pay);
      ao += q.naive;
      an += q.naiveNext;
      ro += q.previous;
      rn += q.next;
      flip += Number(q.flip);
      const cells = $("weekRows").rows[j].cells;
      for (const [col, n, d] of [
        [3, q.naiveNext, q.naive],
        [4, q.next, q.previous],
      ]) {
        cells[col].textContent = change(n, d);
        tone(cells[col], n, d);
      }
      cells[0].parentElement.classList.toggle("reversed", q.flip);
    });
    put("approx", change(an, ao));
    put("actual", change(rn, ro));
    tone($("approx"), an, ao);
    tone($("actual"), rn, ro);
    put("amtsA", yen(ao, 100n) + " → " + yen(an, 100n));
    put("amtsR", yen(ro, 100n) + " → " + yen(rn, 100n));
    const gap = (Number(rn * ao - an * ro) * 100) / Number(ao * ro);
    put(
      "weekText",
      flip
        ? w(
            `At list price the shortcut reverses the direction in ${flip} of 16 weeks, and in the combined total.`,
            `按原价，${flip} 周的估算方向与逐次复算相反，16 周合计也算反了。`,
          )
        : w(
            `The direction matches in all 16 weeks. The shortcut overstates the overall saving by ${gap.toFixed(2)} percentage points.`,
            `16 周的涨跌方向都算对了。按周平均仍把总体降幅多算了 ${gap.toFixed(2)} 个百分点。`,
          ),
    );
  }
  for (const b of document.querySelectorAll("[data-pay]"))
    b.onclick = () => renderWeeks(BigInt(b.dataset.pay));
  const errors = {
    header: w(
      "Use one of the two exact headers, with no extra columns.",
      "请使用两种英文表头之一，不要添加其他列。",
    ),
    columns: w("Expected only two count columns.", "只保留两列计数。"),
    integer: w(
      "Enter a nonnegative integer with no commas or extra leading zeros.",
      "请输入不带千位分隔符和多余前导零的非负整数。",
    ),
    range: w(
      "Check the limits. Each input must be 1–1,000,000. Each output must be 0–1,000,000.",
      "每次输入须为 1 至 1,000,000，输出须为 0 至 1,000,000。",
    ),
    size: w(
      "Use the local script for more than 4 MB or 200,000 rows. The summary supports one billion calls.",
      "超过 4 MB 或 20 万行时，先用本机脚本汇总。汇总表最多支持 10 亿次请求。",
    ),
    width: w("A count line is too long. Remove non-count columns.", "这一行过长。请删除用量以外的列。"),
    empty: w("Supply at least one valid request.", "至少需要一条有效请求。"),
    band: w("Use the three bands exactly as shown in the instructions.", "请按说明中的三个档位填写。"),
    missing: w("Include all three bands, even when a row is zero.", "三个档位都要填，空档请填零。"),
    duplicate: w("Each band should appear once.", "每档只能出现一次。"),
    sum: w("Counts do not fit the selected band. Check the totals.", "次数与该档的总量不相容，请核对。"),
    money: w(
      "Enter a nonnegative amount with at most 7 decimal places.",
      "请填写非负金额，最多七位小数。",
    ),
    cases: w(
      "Check task counts. The three accepted groups cannot exceed all assigned tasks.",
      "核对任务数。派发总数要大于零，三组合格任务不能超过总数。",
    ),
    hits: w("Hits cannot exceed the input total.", "全部命中数不能超过输入总量。"),
    hitsLong: w(
      "The number of long-input hits is inconsistent with the available inputs.",
      "长输入命中数与两档可容纳的数量不符。",
    ),
    file: w("Could not read a UTF-8 count file.", "未能读入 UTF-8 计数表。"),
  };
  function message(error) {
    const prefix = error.line ? w(`Line ${error.line}. `, `第 ${error.line} 行，`) : "";
    return prefix + (errors[error.code] || errors.file);
  }
  const samples = {
    a: Meter.rawHeader + "\n128000,12000\n128001,1000",
    b: Meter.rawHeader + "\n128000,1000\n128001,12000",
    edge: Meter.rawHeader + "\n128000,1000\n128001,1000\n256000,1000\n256001,1000",
  };
  let data = null,
    method = "price",
    version = 0,
    source = "a";
  function pending(problem) {
    for (const id of ["calculated", "bandsWrap"]) $(id).hidden = true;
    for (const id of ["receipt", "reduce"]) $(id).disabled = true;
    $("err").hidden = !problem;
    put("err", problem || "");
  }
  function setSource(k) {
    source = k;
    $("pairNote").hidden = source !== "a" && source !== "b";
    select("example", k);
    put("origin", k === "local" ? w("Your counts", "本机输入") : w("Example", "示例"));
  }
  function rows(t) {
    const body = $("parts");
    body.replaceChildren();
    t.forEach(([n, p, o], i) => {
      const tr = document.createElement("tr"),
        th = document.createElement("th");
      th.setAttribute("scope", "row");
      th.textContent = ["≤128K", "(128,256]K", ">256K"][i];
      tr.append(th);
      for (const x of [n, p, o]) {
        const el = document.createElement("td");
        el.textContent = comma(x);
        tr.append(el);
      }
      body.append(tr);
    });
  }
  function price() {
    const pct = BigInt($("pay").value);
    put("payText", pct + "%");
    if (!data) return;
    try {
      const t = Meter.plan(data);
      const billed = $("billed").value.trim();
      if (billed) {
        t.base = Meter.amount(billed);
        t.meanOld = t.base;
      }
      put("oldBasis", billed ? w("Old cost entered", "旧费用自填") : w("Old snapshot", "旧快照"));
      put(
        "origin",
        source === "local"
          ? w("Your counts", "本机输入")
          : billed
            ? w("Example + your cost", "示例与自填费用")
            : w("Example", "示例"),
      );
      let next, delta, answer, why, footer;
      const old = yen(t.base, 1n, null);
      if (method === "price") {
        const q = Meter.discount(t, pct);
        next = yen(q.next, 100n, null);
        delta = change(q.next, q.previous);
        const eq = fixed(100n * t.base, t.list);
        const threshold =
          t.base >= t.list
            ? w(
                "The replacement does not cost more even at list price.",
                "即使按原价，新型号费用也不更高。",
              )
            : w(
                `Break-even is about ${eq}% of the new list price.`,
                `打平所需的新型号实付比例约为 ${eq}%。`,
              );
        const mean = change(q.naiveNext, q.naive);
        answer = threshold;
        why =
          (t.positive === 1
            ? w(
                "Only one band is used. The average is sufficient here.",
                "本次都在同一档，按平均长度足以复算。",
              )
            : w(
                `Pricing from this period’s mean input alone would show ${mean}.`,
                `若按这一整段的平均输入长度估算，变化为 ${mean}。`,
              )) + (q.flip ? w(" That reverses the direction.", " 方向会算反。") : "");
        footer = w(
          `Replacement without cache, at ${pct}% of list.`,
          `新型号无缓存，按原价的 ${pct}% 试算。`,
        );
      } else {
        const hits = Meter.integer($("hits").value.trim()),
          long = $("longHits").value.trim();
        const e = Meter.cache(t, hits),
          exact = long ? Meter.known(e, Meter.integer(long)) : null;
        const high = exact ?? e.worst,
          low = exact ?? e.best;
        next = yen(low, 1n, null) + (high !== low ? " – " + yen(high, 1n, null) : "");
        delta = change(low, t.base) + (high !== low ? " … " + change(high, t.base) : "");
        answer =
          exact === null
            ? mustPay(e)
            : w(
                `${comma(BigInt(long))} of ${comma(hits)} hits on long inputs.`,
                `共命中 ${comma(hits)} 个，其中长输入命中 ${comma(BigInt(long))} 个。`,
              );
        why = w(
          `Long-input hits could range from ${comma(e.minLong)} to ${comma(e.maxLong)} for these totals. This is a count constraint, not measured cache eligibility.`,
          `按数量限制，长输入命中数可在 ${comma(e.minLong)} 至 ${comma(e.maxLong)} 之间。是否可复用还需核实。`,
        );
        footer = w(
          `List price. ${comma(hits)} implicit hits in this period. No cross-week constraints.`,
          `原价，本期隐式命中 ${comma(hits)} 个，无逐周限制。`,
        );
      }
      put(
        "summary",
        w(
          `${comma(t.n)} calls · ${comma(t.p)} in · ${comma(t.o)} out`,
          `${comma(t.n)} 次调用，输入 ${comma(t.p)}，输出 ${comma(t.o)}`,
        ),
      );
      if (billed) {
        footer =
          w("Old basis supplied separately for these same calls. ", "同批旧费用由使用者填写。") + footer;
        if (t.base === 0n) {
          delta = w("No percentage", "百分比无定义");
          answer = w(
            "The entered old cost is zero. Compare the amounts directly.",
            "自填旧费用为零，直接比较金额。",
          );
          why = w(
            "Check whether the old price included temporary credits.",
            "请核对旧账单是否使用了临时抵扣。",
          );
        }
      }
      put("costOld", old);
      put("costNew", next);
      put("rateDelta", delta);
      $("rateDelta").style.color = delta.includes("+")
        ? delta.includes("−")
          ? "var(--ink)"
          : "var(--hot)"
        : delta.includes("−")
          ? "var(--green)"
          : "var(--ink)";
      put("conclusion", answer);
      put("why", why);
      put(
        "printBasis",
        footer +
          w(
            " CNY. Beijing, non-thinking. Lengths held fixed. Values shown rounded.",
            " 北京地域，人民币，非思考模式。固定用量，金额按显示精度舍入。",
          ),
      );
      $("calculated").hidden = false;
      $("bandsWrap").hidden = false;
      $("err").hidden = true;
      put("err", "");
      $("reduce").disabled = false;
      $("receipt").disabled = false;
    } catch (e) {
      pending(message(e));
    }
  }
  function commit() {
    ++version;
    data = null;
    try {
      data = Meter.parse($("block").value);
      rows(data);
      price();
    } catch (e) {
      pending(message(e));
    }
  }
  function invalidate() {
    version++;
    data = null;
    setSource("local");
    $("hits").value = "0";
    $("billed").value = "";
    $("longHits").value = "";
    pending(w("Counts changed. Recalculate to update the check.", "用量已变化，请复算后再查看结果。"));
  }
  function switchMode(k) {
    method = k;
    select("method", k);
    $("priceOpts").hidden = k !== "price";
    $("cacheOpts").hidden = k === "price";
    price();
  }
  for (const b of document.querySelectorAll("[data-example]")) {
    b.onclick = () => {
      invalidate();
      const k = b.dataset.example;
      setSource(k);
      $("block").value = samples[k];
      $("pay").value = "80";
      switchMode("price");
      commit();
    };
  }
  for (const b of document.querySelectorAll("[data-method]"))
    b.onclick = () => switchMode(b.dataset.method);
  for (const b of document.querySelectorAll("[data-discount]"))
    b.onclick = () => {
      $("pay").value = b.dataset.discount;
      price();
    };
  for (const id of ["hits", "longHits", "pay", "billed"]) $(id).addEventListener("input", price);
  $("compute").onclick = commit;
  $("block").addEventListener("input", invalidate);
  $("blank").onclick = () => {
    $("block").value = "";
    invalidate();
    pending();
    $("parts").replaceChildren();
    $("block").focus();
  };
  $("file").addEventListener("change", async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    event.target.value = "";
    invalidate();
    const marker = version;
    $("block").value = "";
    if (file.size > 4000000) {
      pending(errors.size);
      return;
    }
    try {
      const content = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
      if (marker !== version) return;
      const approved = Meter.parse(content);
      // Never echo a bad file, its name, or the individual records.
      $("block").value = Meter.dump(approved);
      commit();
    } catch (e) {
      if (marker === version) pending(message(e));
    }
  });
  $("reduce").onclick = () => {
    if (!data || $("reduce").disabled) return;
    const blob = new Blob([Meter.dump(data)], { type: "text/csv;charset=utf-8" });
    const key = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = key;
    a.download = "token-bands.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(key), 1500);
  };
  function print(which) {
    document.body.dataset.print = which;
    try {
      window.print();
    } finally {
      delete document.body.dataset.print;
    }
  }
  $("receipt").onclick = () => print("receipt");
  $("pilotPrint").onclick = () => print("pilot");
  const fields = ["size", "lost", "won", "shared", "paidOld", "paidNew", "wage"];
  function updatePilot() {
    try {
      const v = fields.map((id, j) =>
        j < 4 ? Meter.integer($(id).value.trim(), undefined, 1000000000n) : Meter.amount($(id).value),
      );
      const [n, lost, won, , oldFee, newFee, hour] = v,
        p = Meter.pilot(...v);
      const fmt = (a) => (a ? yen(...a, null) : w("No passes", "无合格件"));
      put("unitOld", fmt(p.unitOld));
      put("unitNew", fmt(p.unitNew));
      put("nOld", comma(p.oldPassed) + " / " + comma(n));
      put("nNew", comma(p.newPassed) + " / " + comma(n));
      let text =
        p.perDelta === null
          ? w(
              "A model passed no tasks. Its cost per pass is undefined.",
              "有一方未通过任何任务，无法比较每件合格成本。",
            )
          : p.perDelta === 0n
            ? w("Cost per accepted task is equal.", "合格任务的单件费用相同。")
            : p.perDelta < 0n
              ? w("The replacement costs less per accepted task.", "新版每件合格任务的成本更低。")
              : w("The replacement costs more per accepted task.", "新版每件合格任务的成本更高。");
      if (newFee < oldFee)
        text =
          w(
            `Total spending falls by ${yen(oldFee - newFee, 1n, null)}. `,
            `总费用省了 ${yen(oldFee - newFee, 1n, null)}。`,
          ) + text;
      put("unitResult", text);
      const exactTime = p.seconds ? fixed(...p.seconds, 2) : null;
      const time = exactTime === "0.00" ? "<0.005" : exactTime;
      put(
        "labor",
        time
          ? w(
              `${time} extra seconds of review per assigned task would consume the entire fee saving, before differences in quality.`,
              `平均每个派发任务多花约 ${time} 秒复核，就会耗完总费用的节省。这还没计入质量差异。`,
            )
          : hour === 0n
            ? w("Hourly cost is unknown.", "未设工时成本。")
            : w(
                "There is no total fee saving to fund extra review.",
                "没有可用于额外复核的总费用节省。",
              ),
      );
      put(
        "lostWork",
        w(
          `Old only ${comma(lost)}. New only ${comma(won)}. Neither passed ${comma(p.neither)}.`,
          `旧版独有 ${comma(lost)} 件，新版独有 ${comma(won)} 件。两边都未通过 ${comma(p.neither)} 件。`,
        ),
      );
      $("pOut").hidden = false;
      $("pilotError").hidden = true;
      $("pilotPrint").disabled = false;
    } catch (e) {
      $("pOut").hidden = true;
      $("pilotError").hidden = false;
      $("pilotPrint").disabled = true;
      put("pilotError", message(e));
    }
  }
  for (const k of fields)
    $(k).oninput = () => {
      put("pilotOrigin", w("Your counts", "本机输入"));
      updatePilot();
    };
  $("pilotReset").onclick = () => {
    for (const k of fields) $(k).value = $(k).defaultValue;
    put("pilotOrigin", w("Example", "示例"));
    updatePilot();
  };
  const updateSwitch = () => {
    const hash = ["#replay", "#check", "#pilot", "#rates", "#methods"].includes(location.hash)
      ? location.hash
      : "";
    $("switch").setAttribute("href", (zh ? "../index.html" : "zh/index.html") + hash);
  };
  window.addEventListener("hashchange", updateSwitch);
  paintCache();
  renderWeeks(80n);
  commit();
  updatePilot();
  updateSwitch();
})();
