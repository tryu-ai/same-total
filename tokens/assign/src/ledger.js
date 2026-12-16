/* One Bill. No floating point in the accounting or the optimizations. */
"use strict";
const OneBill = (() => {
  const scale = 10n ** 12n;
  const sum = xs => xs.reduce((a, b) => a + b, 0n);
  const min = (a, b) => a < b ? a : b;
  const max = (a, b) => a > b ? a : b;
  const cmp = (a, b) => a === b ? 0 : a < b ? -1 : 1;
  function gcd(a, b) { while (b) [a, b] = [b, a % b]; return a; }
  const reduced = (n, d) => {
    const g = gcd(n < 0n ? -n : n, d);
    return [String(n / g), String(d / g)];
  };
  function format(n, d, places = 2) {
    if (d <= 0n || !Number.isInteger(places) || places < 0 || places > 18) throw RangeError();
    const v = n < 0n ? -n : n;
    const k = 10n ** BigInt(places);
    const r = (2n * v * k + d) / (2n * d);
    return (n < 0n && r ? "-" : "") + String(r / k) +
      (places ? "." + String(r % k).padStart(places, "0") : "");
  }
  const messages = {
    format: ["Use UTF-8 CSV with one row per line and no empty records.", "请使用 UTF-8 逗号分隔的 CSV，每行一条，去掉空行。"],
    columns: ["Check the header, column order and row length.", "请核对表头、列顺序和每行列数。"],
    id: ["Use short aliases starting with a letter or Han character. Keep IDs distinct, including case.", "用字母或汉字开头的简短代号。检查大小写和重名。"],
    currency: ["Use one three-letter uppercase currency per pool.", "同组只能用一种三位大写币种代码。"],
    counts: ["Use whole token counts up to 18 digits. Each meter must have tokens.", "用最多 18 位整数填 token 数，每个计量项必须大于零。"],
    cost: ["Use a nonnegative charge with at most 12 decimal places. Separate credits, purchases and taxes first.", "费用填非负数，小数最多 12 位。先拆开抵扣、购买和税费。"],
    duplicate: ["One row per meter or team in each pool. Check duplicate rows and aliases.", "每组的计量项或团队只出现一次，请检查重复行和代号。"],
    pool: ["Match pool names on both sides. Every pool needs charges and team totals.", "两表组名必须一致，每组都需要费用和团队总量。"],
    meter: ["Use exact meter names for optional columns. Leave missing readings blank.", "选填列名要与计量项代号完全一致。未知值请留空。"],
    mismatch: ["Team totals minus billed tokens", "团队用量减去账单用量"],
    excess: ["The specified readings exceed a row or column total. Check subtotals and inclusive counts.", "已填明细超过行或列的总数。请检查小计和重复计入的部分。"],
    impossible: ["No allocation satisfies all totals and readings. Zero is a measurement. Leave unknown cells blank.", "总数与明细无法同时成立。零表示确认没有用量，未知值请留空。"],
    limit: ["Split into smaller files or pools. Review the size limits below.", "请拆分文件或缩小每组规模，具体上限见说明。"]
  };
  function fail(code, at = "") {
    const e = new Error(messages[code][0] + (at ? " · " + at : ""));
    e.code = code;
    e.zh = messages[code][1] + (at ? " · " + at : "");
    throw e;
  }
  function table(input, key, columns, extras) {
    if (typeof input !== "string" || input.length > 1500000) fail("limit", key);
    const lines = input.replace(/^\uFEFF/, "").replace(/\r?\n$/, "").split(/\r?\n/);
    if (lines.length < 2) fail("format", key);
    if (lines.length > 5001) fail("limit", key);
    let names;
    const rows = [];
    for (let i = 0; i < lines.length; ++i) {
      const pos = key + " #" + (i + 1);
      if (!lines[i].trim() || /[\x00-\x1f\x7f]/.test(lines[i])) fail("format", pos);
      const fields = lines[i].split(",").map(v => {
        const cell = v.trim();
        if (!cell.includes('"')) return cell;
        if (!/^"[^"]*"$/.test(cell)) fail("format", pos);
        return cell.slice(1, -1).trim();
      });
      if (!i) {
        if (!columns.every((h, j) => fields[j] === h) ||
            (!extras && fields.length !== columns.length) ||
            new Set(fields.map(x => x.toLowerCase())).size !== fields.length) fail("columns", pos);
        if (fields.length > 67) fail("limit", pos);
        names = fields;
      } else {
        if (fields.length !== names.length) fail("columns", pos);
        rows.push({pos, fields});
      }
    }
    return {names, rows};
  }
  const identifier = (s, at) => {
    if (!/^[A-Za-z\u3400-\u9fff][A-Za-z0-9_\u3400-\u9fff-]{0,39}$/.test(s) ||
        /^(?:team|pool|tokens|currency|meter|cost|false|true|null)$/i.test(s)) fail("id", at);
  };
  function tokens(s, at, positive = false) {
    if (!/^(?:0|[1-9][0-9]{0,17})(?:\.0{1,12})?$/.test(s)) fail("counts", at);
    const n = BigInt(s.split(".")[0]);
    if (positive && n === 0n) fail("counts", at);
    return n;
  }
  function units(s, at) {
    if (!/^(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?$/.test(s)) fail("cost", at);
    const [a, b = ""] = s.split(".");
    return BigInt(a) * scale + BigInt(b.padEnd(12, "0"));
  }
  function parse(bill, usage) {
    const left = table(bill, "A", ["pool", "currency", "meter", "tokens", "cost"], false);
    const right = table(usage, "B", ["pool", "team", "tokens"], true);
    const pools = new Map();
    const seen = new Set();
    let cells = 0;
    for (const {fields: [id, currency, name, qty, charge], pos} of left.rows) {
      identifier(id, pos); identifier(name, pos);
      if (!pools.has(id)) {
        if (seen.has(id.toLowerCase())) fail("id", pos);
        seen.add(id.toLowerCase());
        pools.set(id, {id, currency, bills: [], teams: []});
      }
      const g = pools.get(id);
      if (!/^[A-Z]{3}$/.test(currency) || currency !== g.currency) fail("currency", pos);
      if (g.bills.some(b => b.name.toLowerCase() === name.toLowerCase())) fail("duplicate", pos);
      if (g.bills.length >= 24 || pools.size > 200) fail("limit", pos);
      g.bills.push({name, count: tokens(qty, pos, true), amount: units(charge, pos)});
    }
    const opt = right.names.slice(3);
    for (const name of opt) {
      if (![...pools.values()].some(g => g.bills.some(b => b.name === name))) fail("meter", "B #1");
    }
    for (const {fields: [id, name, qty, ...known], pos} of right.rows) {
      const g = pools.get(id);
      if (!g) fail("pool", pos);
      identifier(name, pos);
      if (g.teams.some(t => t.name.toLowerCase() === name.toLowerCase())) fail("duplicate", pos);
      cells += g.bills.length;
      if (g.teams.length >= 100 || cells > 20000) fail("limit", pos);
      const fixed = Array(g.bills.length).fill(null);
      known.forEach((s, j) => {
        if (s === "") return;
        const i = g.bills.findIndex(b => b.name === opt[j]);
        if (i === -1) fail("meter", pos);
        fixed[i] = tokens(s, pos);
      });
      g.teams.push({name, count: tokens(qty, pos), fixed});
    }
    for (const g of pools.values()) {
      if (!g.teams.length) fail("pool", "A · " + g.id);
      const gap = sum(g.teams.map(t => t.count)) - sum(g.bills.map(b => b.count));
      if (gap) fail("mismatch", g.id + " · " + (gap > 0n ? "+" : "") + gap);
    }
    return [...pools.values()];
  }

  // Allocate one row in preference order, without altering an earlier team total.
  // Paths rotate *unfixed* cells of the other teams to free a unit at a preferred meter.
  // A path may pass through several meters. Never assume the missing cells form a rectangle.
  function fill(g, x, space, row, need, order) {
    const colCount = space.length;
    for (const start of order) {
      if (!need) return;
      if (g.teams[row].fixed[start] !== null) continue;
      while (need) {
        const prev = Array(colCount).fill(-1), by = Array(colCount);
        const seen = new Set([row]);
        prev[start] = start;
        const q = [start];
        let end = -1;
        for (let k = 0; k < q.length; ++k) {
          const j = q[k];
          if (space[j]) { end = j; break; }
          for (let h = 0; h < x.length; ++h) {
            if (seen.has(h) || !x[h][j]) continue;
            seen.add(h);
            for (let l = 0; l < colCount; ++l) {
              if (prev[l] >= 0 || g.teams[h].fixed[l] !== null) continue;
              q.push(l); prev[l] = j; by[l] = h;
            }
          }
        }
        if (end < 0) break;
        let change = min(need, space[end]);
        for (let j = end; j !== start; j = prev[j]) change = min(change, x[by[j]][prev[j]]);
        for (let j = end; j !== start; j = prev[j]) {
          x[by[j]][prev[j]] -= change;
          x[by[j]][j] += change;
        }
        x[row][start] += change;
        space[end] -= change;
        need -= change;
      }
    }
    if (need) fail("impossible", g.id);
  }
  function setup(g) {
    const q = g.teams.map(t => t.count - sum(t.fixed.map(x => x ?? 0n)));
    const c = g.bills.map((b, j) => b.count - sum(g.teams.map(t => t.fixed[j] ?? 0n)));
    if ([...q, ...c].some(x => x < 0n)) fail("excess", g.id);
    const multiplier = g.bills.reduce((d, b) => d / gcd(d, b.count) * b.count, 1n);
    const denominator = scale * multiplier;
    const price = g.bills.map(b => b.amount * (multiplier / b.count));
    const amount = sum(g.bills.map(b => b.amount)) * multiplier;
    const total = sum(g.bills.map(b => b.count));
    const order = price.map((_, i) => i).sort((a, b) => cmp(price[a], price[b]) || a - b);
    const x = q.map(() => c.map(() => 0n));
    const space = c.slice();
    q.forEach((need, row) => fill(g, x, space, row, need, order));
    const dot = v => sum(price.map((p, j) => p * v[j]));
    function endpoint(row, top, full = false) {
      const a = x.map(v => v.slice());
      const free = a[row];
      a[row] = c.map(() => 0n);
      fill(g, a, free, row, q[row], top ? order.slice().reverse() : order);
      const actual = h => a[h].map((v, j) => g.teams[h].fixed[j] ?? v);
      const values = actual(row);
      const cost = dot(values);
      if (!full) return {values, cost};
      const matrix = a.map((_, h) => actual(h));
      return {values, cost, matrix, costs: matrix.map(dot)};
    }
    // The hidden count at j has the same cost on both sides once it is observed.
    // The remaining width is symmetric about half of the other capacity.
    // If other rows have holes we relax those restrictions for a safe upper bound.
    function next(row, width) {
      if (!width) return null;
      const usable = order.filter(j => c[j] > 0n && g.teams[row].fixed[j] === null);
      const constrained = g.teams.some((t, h) => h !== row && q[h] &&
        c.some((cap, j) => cap && t.fixed[j] !== null));
      let best = null;
      for (const j of usable) {
        const rest = usable.filter(k => k !== j);
        const cap = sum(rest.map(k => c[k]));
        const qty = min(min(q[row], cap), max(cap / 2n, q[row] - c[j]));
        const take = indices => {
          let z = qty, cost = 0n;
          for (const k of indices) {
            const used = min(z, c[k]); z -= used; cost += price[k] * used;
          }
          return cost;
        };
        const after = min(width, take(rest.slice().reverse()) - take(rest));
        if (!best || after < best.after || (after === best.after && price[j] > price[best.j]))
          best = {j, after, constrained};
      }
      return best && best.after < width ? best : null;
    }
    const results = g.teams.map((t, i) => {
      const low = endpoint(i, false).cost;
      const high = endpoint(i, true).cost;
      return {i, low, high, width: high - low, next: next(i, high - low), proRata: amount * t.count};
    }).sort((a, b) => cmp(b.width, a.width) || a.i - b.i);
    return {...g, denominator, amount, total, price, results, endpoint};
  }
  return {format, reduced, setup, parse, scale, audit: (a, b) => parse(a, b).map(setup)};
})();
if (typeof module !== "undefined" && module.exports) module.exports = OneBill;
