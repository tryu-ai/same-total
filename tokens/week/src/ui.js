"use strict";
(() => {
  const C = WeekCalc,
    U = C.UNIT;
  const zh = document.documentElement.lang.startsWith("zh");
  const t = (e, z) => (zh ? z : e);
  const $ = (id) => document.getElementById(id);
  const add = (parent, tag, label = "", className = "") => {
    const part = document.createElement(tag);
    part.textContent = label;
    if (className) part.className = className;
    parent.append(part);
    return part;
  };
  function put(id, txt) {
    $(id).textContent = txt;
  }
  const fmt = (n, d = 1n, places = 2, plus = false) => {
    if (d === 0n) return "–";
    const mag = 10n ** BigInt(places),
      v = (C.abs(n) * mag * 2n + d) / (2n * d);
    let sign = n < 0n ? "−" : n > 0n && plus ? "+" : "";
    if (v === 0n && n !== 0n)
      return (n < 0n ? ">−" : "<") + (places ? "0." + "0".repeat(places - 1) : "") + "1";
    const tail = places ? "." + String(v % mag).padStart(places, "0") : "";
    return sign + (v / mag).toLocaleString("en-US") + tail;
  };
  const whole = (n) => fmt(n, 1n, 0);
  const pct = (k) =>
    !k || k.base === 0n
      ? k && k.diff === 0n
        ? t("Both zero", "均为零")
        : t("No base", "基数为零")
      : fmt(k.diff * 100n, k.base, 2, true) + "%";
  const dir = (x) => (!x || x.diff === 0n ? "flat" : x.diff > 0n ? "up" : "down");
  function paint(id, x) {
    put(id, pct(x));
    $(id).dataset.dir = dir(x);
  }
  function money(r, key = null, dp = 2) {
    const n = key ? r[key] : 1n;
    return fmt(r.m, U * n, dp);
  }
  function pairMoney([a, b], key = null, dp = 2, prefix = "") {
    return [a, b].map((v) => prefix + money(v, key, dp)).join(" → ");
  }
  function marks(name, selected) {
    document
      .querySelectorAll("[data-" + name + "]")
      .forEach((v) => v.setAttribute("aria-pressed", String(v.dataset[name] === String(selected))));
  }
  function wire(key, fn) {
    document
      .querySelectorAll("[data-" + key + "]")
      .forEach((b) => (b.onclick = () => fn(b.dataset[key])));
  }
  function wipe(el) {
    el.replaceChildren();
    return el;
  }
  const pinned = (j, tariff) =>
    C.validate(
      "money",
      SOURCE.pairs[tariff][j].rows.map(([a, n, c]) => ({
        a: BigInt(a),
        n: BigInt(n),
        m: BigInt(c) * 100000n,
      })),
    );
  const periods = (j) => SOURCE.starts[j] + " → " + SOURCE.starts[j + 1];
  let selected = 1,
    plan = "R",
    minimum = 0;
  const marker = (q) => (dir(q) === "up" ? "↑" : dir(q) === "down" ? "↓" : "=");
  const buttons = [];
  for (let j = 0; j < 15; j++) {
    const btn = add($("choices"), "button");
    btn.type = "button";
    const icon = add(btn, "span");
    icon.setAttribute("aria-hidden", "true");
    const date = add(btn, "time", SOURCE.starts[j + 1]);
    date.dateTime = "2026-" + date.textContent.replace("/", "-");
    btn.onclick = () => {
      selected = j;
      draw();
    };
    buttons.push({ btn, icon });
  }
  function slopes(k, id) {
    const el = wipe($(id));
    const before = Number(k.base),
      after = Number(k.base + k.diff);
    const max = Math.max(before, after);
    for (const value of [before, after])
      add(el, "i").style.width = ((value / max) * 100).toFixed(5) + "%";
    el.lastElementChild.dataset.dir = dir(k);
  }
  function draw() {
    marks("plan", plan);
    marks("min", minimum);
    let changed = 0;
    buttons.forEach(({ btn, icon }, j) => {
      const { perUser: a, perUnit: b } = C.summarize(pinned(j, plan)).weekly;
      let hit = C.opposite(a, b, BigInt(minimum));
      changed += Number(hit);
      btn.classList.toggle("hit", hit);
      btn.setAttribute("aria-pressed", String(j === selected));
      const caption =
        periods(j) +
        t(", per call ", "，每次 ") +
        pct(b) +
        t(", per account ", "，每账号 ") +
        pct(a) +
        (hit ? t(", opposed", "，反向") : "");
      btn.title = caption;
      btn.setAttribute("aria-label", caption);
      icon.textContent = marker(b) + marker(a);
    });
    put("flips", t(`${changed} / 15 opposing pairs`, `${changed} / 15 对反向`));
    const x = pinned(selected, plan),
      s = C.summarize(x).weekly;
    const [a, b] = x.rows;
    put("weekDates", periods(selected));
    put(
      "basis",
      "2026  ·  " +
        plan +
        "  /  " +
        (plan === "R" ? "qwen3.7-plus" : "qwen-plus-2025-12-01") +
        "  ·  " +
        t("Beijing, CNY", "北京，元"),
    );
    paint("callChange", s.perUnit);
    paint("userChange", s.perUser);
    put("callLine", pairMoney(x.rows, "n", 4, "¥"));
    put("userLine", pairMoney(x.rows, "a", 2, "¥"));
    slopes(s.perUser, "userGraph");
    slopes(s.perUnit, "callGraph");
    put("counts", t(`Active labels  ${a.a}`, `活跃账号  ${a.a}`) + " → " + b.a);
    put("strength", t("Calls / account  ", "每账号请求数  ") + pct(s.intensity));
    const drop = SOURCE.pairs[plan][selected].drop;
    const same = C.summarize(x).paired;
    put(
      "subset",
      same
        ? t("Shared labels", "共同账号") +
            "  " +
            x.rows[2].a +
            t("  ·  Per call ", "  ·  单次 ") +
            pct(same.perUnit) +
            t("  ·  Per account ", "  ·  每账号 ") +
            pct(same.perUser)
        : t(
            "Fewer than 10 shared labels. Matched result withheld.",
            "共同账号不足 10 个，未展示共同组结果。",
          ),
    );
    const note = C.opposite(s.perUser, s.perUnit)
      ? C.opposite(s.perUser, s.perUnit, BigInt(minimum))
        ? t("Opposite directions.", "两项方向相反。")
        : t("Opposite, below your cutoff.", "方向相反，未达到所选门槛。")
      : t("Same direction.", "两项同向。");
    put(
      "direction",
      note +
        " " +
        (drop.calls * drop.active < 0
          ? t(
              "Still opposed after removing each week’s largest account.",
              "各自去掉当周费用最高的账号后，仍反向。",
            )
          : t(
              "No conflict without each week’s largest account.",
              "各自去掉当周费用最高的账号后，未见反向。",
            )),
    );
    put(
      "stripText",
      t(
        "Arrows show per call, then per active account. Green marks opposing changes at the selected cutoff. Each bar above uses its own pair as a scale.",
        "箭头依次表示每次请求和每个活跃账号的变化。绿色标出达到门槛的反向周对。上方两组横条各自归一。",
      ),
    );
  }
  draw();
  wire("min", (v) => {
    minimum = +v;
    draw();
  });
  wire("plan", (v) => {
    plan = v;
    draw();
  });
  const june = pinned(4, "R");
  function compareCommon(kind) {
    marks("cohort", kind);
    let only = kind === "matched",
      g = wipe($("squares"));
    g.classList.toggle("sharedOnly", only);
    const area = june.rows.slice(only ? 2 : 0, only ? 4 : 2);
    const m = C.summarize(june);
    const stats = only ? m.paired : m.weekly;
    for (let j = 0; j < 2; j++) {
      const grid = add(g, "div", "", "weekGrid");
      const l = add(grid, "div");
      add(l, "strong", SOURCE.starts[4 + j]);
      add(l, "small", area[j].a + t(" labels", " 个账号"));
      const mk = add(grid, "div", "", "cells");
      mk.setAttribute("aria-hidden", "true");
      for (let k = 0; k < june.rows[j].a; k++)
        add(mk, "i", "", k >= june.rows[j + 2].a ? "only" : "");
    }
    const box = wipe($("cohortResult"));
    add(
      box,
      "span",
      only
        ? t("Per shared account", "共同账号平均费用")
        : t("Per active account", "全部活跃账号平均费用"),
    );
    add(box, "b", pct(stats.perUser)).dataset.dir = dir(stats.perUser);
    add(box, "span", pairMoney(area, "a", 2, "¥"));
    put(
      "cohortNote",
      only
        ? t(
            "Even with cheaper calls, the same labels made 35,177 calls, then 40,854.",
            "单次费用下降了，但同一批账号的请求从 35,177 次增加到 40,854 次。",
          )
        : t(
            "Active labels grew from 23 to 50. Total cost rose by 51.24%.",
            "活跃账号从 23 增到 50，模拟总费用涨了 51.24%。",
          ),
    );
    paint("frequency", stats.intensity);
    paint("perCall", stats.perUnit);
  }
  wire("cohort", compareCommon);
  compareCommon("all");
  const messages = {
    count: t(
      "Counts must be whole numbers from 0 to 1 trillion. Use digits only.",
      "计数需为 0 到 1 万亿的整数。请只填数字。",
    ),
    amount: t(
      "Enter a nonnegative amount up to 1 trillion. Use up to 12 decimal places.",
      "金额或积分须在 0 到 1 万亿之间，最多 12 位小数。",
    ),
    weekly: t(
      "Account counts must be positive in both weeks and in the plan.",
      "两周和预计账号数都必须大于零。",
    ),
    units: t("Each included account needs at least one unit.", "每个计入的账号至少要有一个单位。"),
    days: t(
      "Each reported account can contribute one to seven days per week. Check both groups.",
      "每个有记录的账号每周有 1 至 7 个账号日，请同时检查共同组和剩余组。",
    ),
    same: t(
      "The same number of accounts must appear in both shared rows.",
      "共同组两行的账号数必须相等。",
    ),
    empty: t(
      "A group with no accounts cannot have usage or amounts.",
      "账号为零的组不能有用量或消耗。",
    ),
    part: t(
      "Shared accounts and their usage must fit inside each week's totals.",
      "共同组的账号数、单位数和消耗不能超过各周合计。",
    ),
    rest: t(
      "Leave at least one unit for each account outside the shared group.",
      "共同组之外的每个账号至少应剩一个单位。",
    ),
    all: t(
      "All accounts are shared in this week. The other numbers must match too.",
      "这周全部账号都在共同组内，其他数字也应相同。",
    ),
    file: t(
      "Use only the small summary CSV from this page or prep.py. Do not select raw reports.",
      "只可使用本页或 prep.py 的汇总 CSV。请勿选择原始报表。",
    ),
  };
  const message = (e) => (Object.hasOwn(messages, e.message) ? messages[e.message] : messages.file);
  let measure = "money",
    serial = 0,
    last = null,
    datasetLabel = "";
  let modeName = () => (measure === "money" ? t("Amount", "金额") : t("Credits", "积分"));
  let unitName = () => (measure === "money" ? t("Calls", "请求数") : t("Account-days", "账号日"));
  function labels() {
    marks("mode", measure);
    const units = measure === "money";
    put(
      "allTitle",
      units
        ? t("All active accounts", "全部活跃账号")
        : t("All reported accounts", "全部有记录账号"),
    );
    document.querySelectorAll(".feeUnit").forEach((e) => (e.textContent = modeName()));
    document.querySelectorAll(".usageUnit").forEach((e) => (e.textContent = unitName()));
    put(
      "modeInfo",
      units
        ? t(
            "One currency. Include all attempts, including retries. Count only labels with a call.",
            "同一币种，包含重试等全部调用。活跃账号至少有一次请求。",
          )
        : t(
            "One account-day is one per-user record on a day. Include zero-credit records. These figures are not an invoice.",
            "一个账号日是一个账号在一天内的一条记录。含零积分记录。实际扣费另查账单。",
          ),
    );
    put(
      "budgetInfo",
      units
        ? t(
            "At week two's cost per call and activity per account.",
            "按第二周的单次费用和每账号请求数试算。",
          )
        : t(
            "At week two's credits per reported account-day and days per account.",
            "按第二周的每账号日消耗和每账号的记录天数试算。",
          ),
    );
  }
  function readInputs() {
    let rows = [];
    for (let j = 0; j < ($("paired").checked ? 4 : 2); j++)
      rows.push(C.line(...["a", "n", "m"].map((k) => $(k + j).value.trim())));
    return C.validate(measure, rows);
  }
  function resetTarget() {
    for (const k of ["limit", "future"]) {
      $(k).value = "";
      $(k).placeholder = "";
    }
  }
  function source(name, key = "") {
    put("origin", name);
    datasetLabel = name;
    marks("example", key);
  }
  function replaceData(pack, name, key = "") {
    serial++;
    measure = pack.k;
    labels();
    resetTarget();
    source(name, key);
    for (let j = 0; j < 4; j++) {
      const obj = pack.rows[j];
      for (let k of ["a", "n", "m"])
        $(k + j).value = obj ? (k === "m" ? C.plain(obj.m) : String(obj[k])) : "";
    }
    $("paired").checked = pack.rows.length === 4;
    refresh();
  }
  function loadExample(key) {
    if (key === "june") replaceData(june, "R · " + periods(4), key);
    else replaceData(C.read(SOURCE.demo[key]), t("Invented example", "虚构样例"), key);
  }
  function clear(k = measure) {
    replaceData({ k, rows: [] }, t("Blank", "空白"));
  }
  wire("mode", (k) => {
    if (measure !== k) clear(k);
  });
  wire("example", loadExample);
  $("empty").onclick = () => clear();
  $("loadWeeks").onclick = () => {
    replaceData(pinned(selected, plan), plan + " · " + periods(selected));
    location.hash = "check";
    $("checkTitle").focus({ preventScroll: true });
    $("check").scrollIntoView();
  };

  function bridge(id, lines) {
    const root = wipe($(id));
    for (const [title, amount] of lines) {
      const r = add(root, "div");
      add(r, "span", title);
      add(r, "b", amount);
    }
  }
  function groupFees(m) {
    return [
      [t("Change for shared accounts", "共同组的消耗变化"), fmt(m.shared, U, 2, true)],
      [t("Add labels seen only in week 2", "加上仅第二周出现的账号"), fmt(m.only1, U, 2, true)],
      [t("Subtract labels only in week 1", "减去仅第一周出现的账号"), fmt(-m.only0, U, 2, true)],
      [t("Total change", "合计变化"), fmt(m.shared + m.only1 - m.only0, U, 2, true)],
    ];
  }
  function components(p) {
    return [
      t("Account count", "账号数"),
      t("Units per account", "每账号单位数"),
      t("Amount per unit", "每单位消耗"),
    ].map((label, i) => [label, fmt(p[i][0], p[i][1] * U, 2, true)]);
  }
  function paintResults(pack) {
    let { weekly: w, paired: h, pieces, movement } = C.summarize(pack);
    let rows = pack.rows,
      same = rows.slice(2);
    const ai = measure === "credits";
    const rising = w.perUser.diff > 0n;
    let headline;
    if (h && w.perUser.diff * h.perUser.diff < 0n) {
      headline = rising
        ? t(
            "Overall average up. The same accounts used less.",
            "全体均值升，连续出现的账号反而降。",
          )
        : t(
            "Overall average down. The same accounts used more.",
            "全体均值降，连续出现的账号反而升。",
          );
    } else if (w.perUnit.diff * w.perUser.diff < 0n) {
      headline = rising
        ? t("Lower per unit. Higher per account.", "每单位消耗降，每账号反而升。")
        : t("Higher per unit. Lower per account.", "每单位消耗升，每账号反而降。");
    } else if (w.bill.diff * w.perUser.diff < 0n) {
      headline = rising
        ? t("The total fell while the average rose.", "总消耗下降，每账号反而升。")
        : t("The average fell while the total rose.", "每账号消耗下降，总消耗反而升。");
    } else {
      headline = ai
        ? t("Compare reported credits on the same scope.", "按同一范围比较报告中的积分。")
        : t("Check the mix behind the total.", "看看总金额背后的用量变化。");
    }
    put("finding", headline);
    const tile = (id, caption, change, txt) => {
      $(id).previousElementSibling.textContent = caption;
      if (change) paint(id, change);
      else {
        put(id, "–");
        $(id).dataset.dir = "flat";
      }
      put(id + "Meta", txt);
    };
    tile(
      "total",
      ai ? t("AI credits", "AI 积分") : t("Total amount", "总金额"),
      w.bill,
      pairMoney(rows),
    );
    tile(
      "active",
      ai ? t("Per reported account", "每个有记录账号") : t("Per active account", "每个活跃账号"),
      w.perUser,
      pairMoney(rows, "a"),
    );
    tile(
      "common",
      t("Per shared account", "每个共同账号"),
      h?.perUser,
      h
        ? pairMoney(same, "a")
        : same.length
          ? t("No overlap", "无交集")
          : t("Not provided", "未提供"),
    );
    tile(
      "rate",
      ai ? t("Per account-day", "每账号日") : t("Per call", "每次请求"),
      w.perUnit,
      pairMoney(rows, "n", 4),
    );
    bridge("pieces", components(pieces));
    bridge("movement", movement ? groupFees(movement) : []);
    put(
      "whatNext",
      movement
        ? h
          ? t(
              `Labels present in both weeks: ${whole(rows[2].a)}. ${unitName()} per shared account changed by ${pct(h.intensity)}. Check accepted work before judging value.`,
              `共同组有 ${whole(rows[2].a)} 个账号。组内每账号${unitName()}变化 ${pct(h.intensity)}。还要核对合格产出，才能判断是否划算。`,
            )
          : t(
              "No shared labels. Check that account keys were stable. These weeks do not compare the same group.",
              "没有共同账号，请核对标识是否稳定。两周不能直接比较同一组。",
            )
        : t(
            "To check the same group, get counts and totals for the intersection of account labels. Two overall totals cannot supply them.",
            "若要核对同一批账号，还需要共同组两周的计数和消耗。两周总量不能直接推出它们。",
          ),
    );
  }
  function invalidate(e) {
    last = null;
    wipe($("sheet"));
    $("results").hidden = true;
    $("emptyResult").hidden = false;
    $("save").disabled = $("print").disabled = true;
    for (const k of ["limit", "future"]) {
      $(k).placeholder = "";
    }
    put("space", "");
    $("budgetError").hidden = true;
    put("inputError", e ? message(e) : "");
    $("inputError").hidden = !e;
  }
  function refresh() {
    serial++;
    $("commonRows").hidden = !$("paired").checked;
    const nothing = ![...document.querySelectorAll("fieldset:not([hidden]) .inputrow input")].some(
      (n) => n.value,
    );
    if (nothing) {
      invalidate(null);
      return;
    }
    let data;
    try {
      data = readInputs();
    } catch (e) {
      invalidate(e);
      return;
    }
    last = data;
    $("results").hidden = false;
    $("emptyResult").hidden = true;
    $("inputError").hidden = true;
    put("inputError", "");
    $("save").disabled = false;
    paintResults(data);
    budget();
  }
  function budget() {
    $("print").disabled = true;
    wipe($("sheet"));
    $("budgetError").hidden = true;
    put("space", "");
    if (!last) return;
    const q = last.rows[1];
    $("future").placeholder = String(q.a);
    $("limit").placeholder = C.plain(q.m);
    let acct, cap, answer;
    try {
      acct = C.uint($("future").value.trim() || String(q.a));
      cap = C.price($("limit").value.trim() || C.plain(q.m));
      answer = C.budget(measure, q, acct, cap);
    } catch (e) {
      put("budgetError", message(e));
      $("budgetError").hidden = false;
      return;
    }
    let detail = t(
      "A zero second-week amount cannot set a volume limit.",
      "第二周消耗为零，无法反推用量上限。",
    );
    const ai = measure === "credits";
    if (answer) {
      const need = fmt(answer.full[0], answer.full[1] * U),
        units = whole(answer.count),
        remaining = fmt(answer.gap[0], answer.gap[1] * U, 2, true);
      const capacity = ai
        ? t(`Up to ${units} reported account-days.`, `最多 ${units} 个账号日。`)
        : t(`Up to ${units} calls.`, `最多 ${units} 次请求。`);
      const warn = answer.enough
        ? ""
        : t(" Fewer units than accounts.", " 单位数不够每个预计账号用一次。");
      detail = t(
        `At the same intensity you need ${need}. Budget gap (budget less need) ${remaining}. ${capacity}${warn}`,
        `维持原频率需 ${need}，额度减需求为 ${remaining}。${capacity}${warn}`,
      );
    }
    put("space", detail);
    $("print").disabled = false;
    sheet(last, acct, cap, detail);
  }
  function sheet(pack, n, limit, detail) {
    const out = wipe($("sheet")),
      d = C.summarize(pack);
    const heading = t("Same Total  /  Two-week check", "Same Total  /  两周复核");
    add(out, "strong", heading + "      ·      " + datasetLabel);
    add(out, "h1", $("finding").textContent);
    add(
      out,
      "p",
      measure === "credits"
        ? t(
            "AI credit consumption. One account-day per reported user-day. Check billing separately.",
            "AI 积分用量。每条有记录的账号日计一个单位。不能当作账单。",
          )
        : t(
            "Single currency, with one unit per call. Includes all attempts if counted in the input.",
            "同一币种，每次请求为一单位。是否包含全部重试取决于输入。",
          ),
    );
    function table(titles, values) {
      const table = add(out, "table");
      const head = add(add(table, "thead"), "tr");
      for (const s of titles) add(head, "th", s).scope = "col";
      const body = add(table, "tbody");
      for (const line of values) {
        const tr = add(body, "tr");
        line.forEach((value, index) => {
          const el = add(tr, index === 0 ? "th" : "td", value);
          if (!index) el.scope = "row";
        });
      }
    }
    add(out, "h2", t("Totals and overlap", "合计与交集"));
    table(
      [t("Week", "周期"), t("Accounts", "账号数"), unitName(), modeName()],
      pack.rows.map((r, j) => [
        $("grp" + j).firstElementChild.textContent,
        whole(r.a),
        whole(r.n),
        C.plain(r.m),
      ]),
    );
    table(
      [t("Measure", "口径"), t("Week 1 → 2", "第一周 → 第二周"), t("Change", "相对变化")],
      ["total", "active", "common", "rate"].map((id) => [
        $(id).previousElementSibling.textContent,
        $(id + "Meta").textContent,
        $(id).textContent,
      ]),
    );
    add(out, "h2", t("What changed", "变化分解"));
    const names = t(
      "Shared / only second / subtract only first / total",
      "共同组变化 / 仅第二周 / 减仅第一周 / 合计",
    );
    if (d.movement)
      add(
        out,
        "p",
        names +
          "   " +
          groupFees(d.movement)
            .map((x) => x[1])
            .join("  /  "),
      );
    add(out, "p", $("whatNext").textContent);
    add(
      out,
      "p",
      t(
        "Sequential effects (accounts, intensity, amount per unit) ",
        "依次替换账号数、每账号单位数、每单位消耗的影响为 ",
      ) +
        components(d.pieces)
          .map((x) => x[1])
          .join("  /  ") +
        t(". Order matters. Amounts rounded independently.", "。与替换顺序有关。各项独立舍入。"),
    );
    add(out, "h2", t("Next week at the same amount per unit", "固定第二周每单位消耗的试算"));
    add(
      out,
      "p",
      t(
        `${whole(n)} planned accounts. Budget ${C.plain(limit)}. ${detail}`,
        `预计 ${whole(n)} 个账号。额度 ${C.plain(limit)}。${detail}`,
      ),
    );
    add(
      out,
      "p",
      t(
        "Verify the reporting scope, coverage and value of completed work. A missing account is not proof of churn. Keep this sheet confidential. Public replay figures adapted from FreeInference, Nixon et al. (2026), CC BY 4.0. Fixed list prices without cache.",
        "请核报表范围、记录完整性和合格产出。未出现不代表流失。自行保管。公开回放数据汇总自 FreeInference，Nixon 等，2026，CC BY 4.0，固定原价、不计缓存。",
      ) + " tryu-ai.github.io/same-total/tokens/week/",
      "foot",
    );
  }
  function edit() {
    source(t("Edited here", "本机修改"));
    refresh();
  }
  for (const input of document.querySelectorAll(".inputrow input"))
    input.addEventListener("input", edit);
  $("paired").onchange = edit;
  $("future").oninput = budget;
  $("limit").oninput = budget;
  $("upload").onchange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    e.target.value = "";
    clear();
    const run = ++serial;
    try {
      if (file.size > 2048) throw new Error("file");
      const raw = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
      if (run !== serial) return;
      const data = C.read(raw);
      replaceData(data, t("Local summary", "本机汇总"));
    } catch (error) {
      if (run !== serial) return;
      source(t("Invalid CSV", "汇总有误"));
      invalidate(new Error("file"));
    }
  };
  $("save").onclick = () => {
    if (!last) return;
    const url = URL.createObjectURL(new Blob([C.csv(last)], { type: "text/csv;charset=UTF-8" }));
    const a = add(document.body, "a");
    a.href = url;
    a.download = "two-weeks.csv";
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 800);
  };
  $("print").onclick = () => {
    if (last && !$("print").disabled) window.print();
  };
  function locale() {
    let hash = location.hash;
    if (!["#pairs", "#both", "#check", "#how"].includes(hash)) hash = "";
    $("lang").href = $("lang").getAttribute("href").split("#")[0] + hash;
  }
  window.addEventListener("hashchange", locale);
  locale();
  loadExample("money");
})();
