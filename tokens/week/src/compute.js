"use strict";
const WeekCalc = (() => {
  const UNIT = 10n ** 12n;
  const MAX = 10n ** 12n;
  const HEADER = "measure,group,accounts,units,amount";
  const TAGS = ["first", "second", "both_first", "both_second"];
  const abs = (n) => (n < 0n ? -n : n);
  const ensure = (yes, msg) => {
    if (!yes) throw new Error(msg);
  };
  function uint(t) {
    ensure(typeof t === "string" && /^(0|[1-9][0-9]{0,12})$/.test(t), "count");
    const n = BigInt(t);
    ensure(n <= MAX, "count");
    return n;
  }
  function price(t) {
    ensure(typeof t === "string" && /^(0|[1-9][0-9]{0,12})(\.[0-9]{1,12})?$/.test(t), "amount");
    const [x, y = ""] = t.split(".");
    const result = BigInt(x) * UNIT + BigInt(y.padEnd(12, "0"));
    ensure(result <= MAX * UNIT, "amount");
    return result;
  }
  function plain(v) {
    ensure(v >= 0n, "amount");
    const decimal = String(v % UNIT)
      .padStart(12, "0")
      .replace(/0+$/, "");
    return (v / UNIT).toString() + (decimal ? "." + decimal : "");
  }
  function shape(k, r) {
    ensure(
      r && typeof r.a === "bigint" && typeof r.n === "bigint" && typeof r.m === "bigint",
      "row",
    );
    ensure(
      0n <= r.a && r.a <= MAX && 0n <= r.n && r.n <= MAX && 0n <= r.m && r.m <= MAX * UNIT,
      "row",
    );
    if (!r.a) ensure(!r.n && !r.m, "empty");
    ensure(r.n >= r.a, "units");
    if (k === "credits") ensure(r.n <= 7n * r.a, "days");
  }
  function line(a, n, m) {
    return { a: uint(a), n: uint(n), m: price(m) };
  }
  function validate(k, rows) {
    ensure(["credits", "money"].includes(k), "measure");
    ensure(rows.length === 2 || rows.length === 4, "row");
    for (const r of rows) shape(k, r);
    ensure(rows[0].a > 0n && rows[1].a > 0n, "weekly");
    if (rows.length === 4) {
      ensure(rows[2].a === rows[3].a, "same");
      for (let j = 0; j < 2; j++) {
        const all = rows[j],
          hit = rows[j + 2];
        ensure(hit.a <= all.a && hit.n <= all.n && hit.m <= all.m, "part");
        const rest = { a: all.a - hit.a, n: all.n - hit.n, m: all.m - hit.m };
        if (rest.a === 0n) ensure(rest.n === 0n && rest.m === 0n, "all");
        else {
          ensure(rest.n >= rest.a, "rest");
          if (k === "credits") ensure(rest.n <= 7n * rest.a, "days");
        }
      }
    }
    return { k, rows };
  }
  function read(input) {
    ensure(typeof input === "string" && input.length <= 2048, "file");
    const rows = input
      .replace(/^\uFEFF/, "")
      .replace(/\r\n/g, "\n")
      .replace(/\n$/, "")
      .split("\n");
    ensure(rows.shift() === HEADER && [2, 4].includes(rows.length), "file");
    const k = rows[0].split(",")[0];
    return validate(
      k,
      rows.map((r, j) => {
        const c = r.split(",");
        ensure(c.length === 5 && c[0] === k && c[1] === TAGS[j], "file");
        return line(...c.slice(2));
      }),
    );
  }
  function csv({ k, rows }) {
    validate(k, rows);
    return (
      [HEADER, ...rows.map((r, j) => [k, TAGS[j], r.a, r.n, plain(r.m)].join(","))].join("\n") +
      "\n"
    );
  }
  function change(x, y, den = "a", num = "m") {
    const a = den ? x[den] : 1n,
      b = den ? y[den] : 1n;
    if (a === 0n || b === 0n) return null;
    return { diff: y[num] * a - x[num] * b, base: x[num] * b };
  }
  function opposite(x, y, min = 0n) {
    return !!(
      x &&
      y &&
      x.base > 0n &&
      y.base > 0n &&
      x.diff * y.diff < 0n &&
      abs(x.diff) * 100n >= min * x.base &&
      abs(y.diff) * 100n >= min * y.base
    );
  }
  function summarize({ k, rows }) {
    validate(k, rows);
    const [p, q, h, g] = rows;
    const weekly = {
      perUser: change(p, q),
      perUnit: change(p, q, "n"),
      intensity: change(p, q, "a", "n"),
      bill: change(p, q, null),
      accounts: change(p, q, null, "a"),
    };
    // Exact additive bridge. Hold old intensity and unit amount while changing
    // account count, then update intensity, finally amount per unit.
    const pieces = [
      [(q.a - p.a) * p.m, p.a],
      [(q.n * p.a - p.n * q.a) * p.m, p.a * p.n],
      [q.m * p.n - p.m * q.n, p.n],
    ];
    const paired =
      h?.a > 0n
        ? {
            perUser: change(h, g),
            perUnit: change(h, g, "n"),
            intensity: change(h, g, "a", "n"),
            bill: change(h, g, null),
          }
        : null;
    const movement = h ? { only0: p.m - h.m, only1: q.m - g.m, shared: g.m - h.m } : null;
    return { weekly, pieces, paired, movement };
  }
  function budget(k, q, accounts, cap) {
    shape(k, q);
    ensure(typeof accounts === "bigint" && accounts > 0n && accounts <= MAX && q.a > 0n, "weekly");
    ensure(typeof cap === "bigint" && cap >= 0n && cap <= UNIT * MAX, "amount");
    if (q.m === 0n) return null;
    const max = (cap * q.n) / q.m;
    const count = k === "credits" && max > 7n * accounts ? 7n * accounts : max;
    return {
      count,
      per: [count, accounts],
      full: [q.m * accounts, q.a],
      gap: [cap * q.a - q.m * accounts, q.a],
      enough: count >= accounts,
    };
  }
  return {
    line,
    price,
    plain,
    uint,
    validate,
    read,
    csv,
    change,
    opposite,
    summarize,
    budget,
    UNIT,
    MAX,
    abs,
  };
})();
if (typeof module !== "undefined" && module.exports) module.exports = WeekCalc;
