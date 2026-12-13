/* Four-column, read-only comparison. Client and command line share the same code. */
(function (root) {
  "use strict";
  const columns = ["automatic_payout_id", "balance_transaction_id", "currency", "net"];
  const maxRows = 100000,
    maxBytes = 12 * 1024 * 1024;
  const unit = 100000000n;
  const token = /^[A-Za-z0-9][A-Za-z0-9_-]{0,95}$/;
  class Fault extends Error {
    constructor(code, side, row = 0) {
      super([side, code, row].join(" "));
      this.code = code;
      this.side = side;
      this.row = row;
    }
  }
  function validSize(s, side) {
    if (
      typeof s !== "string" ||
      s.length > maxBytes ||
      new TextEncoder().encode(s).length > maxBytes
    )
      throw new Fault("size", side);
  }
  function fromBytes(arr, side) {
    if (arr.byteLength > maxBytes) throw new Fault("size", side);
    try {
      return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(arr);
    } catch {
      throw new Fault("encoding", side);
    }
  }
  function decimal(str, side, row) {
    if (!/^-?[0-9]{1,18}(?:\.[0-9]{1,8})?$/.test(str)) throw new Fault("amount", side, row);
    let [whole, part = ""] = str.replace(/^-/, "").split(".");
    return (BigInt(whole) * unit + BigInt(part.padEnd(8, "0"))) * (str[0] === "-" ? -1n : 1n);
  }
  function display(v) {
    let m = v < 0n ? -v : v;
    const frac = (m % unit).toString().padStart(8, "0").replace(/0+$/, "");
    return (v < 0n ? "-" : "") + (m / unit).toString() + (frac ? "." + frac : "");
  }
  function fields(s, side, row) {
    // This projection cannot contain separators, embedded quotes or line breaks.
    // Support optionally quoted cells, reject everything outside the grammar.
    if (!s || s.length > 400) throw new Fault("row", side, row);
    const a = s.split(",");
    if (a.length !== 4) throw new Fault("width", side, row);
    return a.map((c) => {
      if (c.startsWith('"') && c.endsWith('"') && c.length >= 2) c = c.slice(1, -1);
      if (c.includes('"')) throw new Fault("quotes", side, row);
      return c;
    });
  }
  function read(s, side, process) {
    validSize(s, side);
    s = s
      .replace(/^\uFEFF/, "")
      .replaceAll(/\r\n/g, "\n")
      .replace(/\n$/, "");
    if (s.includes("\r")) throw new Fault("row", side);
    let count = 0;
    for (let i = 0; i < s.length; i++)
      if (s.charCodeAt(i) === 10 && ++count > maxRows) throw new Fault("size", side);
    const lines = s.split("\n");
    if (lines.length < 2) throw new Fault("empty", side);
    const h = fields(lines[0], side, 1);
    const order = columns.map((k) => h.indexOf(k));
    if (order.includes(-1)) throw new Fault("header", side, 1);
    for (let i = 1; i < lines.length; i++) {
      const r = i + 1;
      const f = fields(lines[i], side, r);
      const [p, id, cur, net] = order.map((j) => f[j]);
      if (!token.test(p) || !token.test(id)) throw new Fault("key", side, r);
      if (!/^[a-zA-Z]{3}$/.test(cur)) throw new Fault("currency", side, r);
      const c = cur.toUpperCase();
      const amount = decimal(net, side, r);
      process({ i: r, p, id, c, v: amount, k: p + "/" + c });
    }
    return count;
  }
  function compare(a, b) {
    const pairs = new Map(),
      bins = new Map();
    const n = [a, b].map((s, side) =>
      read(s, side ? "B" : "A", (x) => {
        if (!pairs.has(x.id)) pairs.set(x.id, [[], []]);
        pairs.get(x.id)[side].push(x);
        if (!bins.has(x.k))
          bins.set(x.k, {
            k: x.k,
            p: x.p,
            c: x.c,
            n: [0, 0],
            total: [0n, 0n],
            different: false,
            flagged: false,
          });
        const bin = bins.get(x.k);
        bin.n[side]++;
        bin.total[side] += x.v;
      }),
    );
    let exact = 0,
      reviewRows = [0, 0];
    const findings = [],
      tally = { duplicate: 0, onlyA: 0, onlyB: 0, move: 0, amount: 0, currency: 0, multiple: 0 };
    for (const [id, [a, b]] of pairs) {
      let issue,
        changed = [];
      if (a.length > 1 || b.length > 1) issue = "duplicate";
      else if (!b.length) issue = "onlyA";
      else if (!a.length) issue = "onlyB";
      else {
        if (a[0].p !== b[0].p) changed.push("move");
        if (a[0].c !== b[0].c) changed.push("currency");
        if (a[0].v !== b[0].v) changed.push("amount");
        if (!changed.length) {
          exact++;
          continue;
        }
        issue = changed.length > 1 ? "multiple" : changed[0];
      }
      tally[issue]++;
      reviewRows[0] += a.length;
      reviewRows[1] += b.length;
      // Compare multisets separately from key ambiguity. Equal duplicated rows in
      // both files need review, yet are not evidence that one export has changed.
      const diff = new Map();
      for (const side of [a, b])
        for (const x of side) {
          bins.get(x.k).flagged = true;
          const key = x.k + "|" + x.v;
          diff.set(key, (diff.get(key) || 0) + (side === a ? 1 : -1));
        }
      for (const [key, count] of diff) if (count) bins.get(key.split("|")[0]).different = true;
      findings.push({ id, a, b, issue, changed, hidden: false });
    }
    const totals = { hidden: 0, clear: 0, review: 0, visible: 0 };
    for (const x of bins.values()) {
      x.total = x.total.map(display);
      const even = x.n[0] === x.n[1] && x.total[0] === x.total[1];
      x.status = !even ? "visible" : x.different ? "hidden" : x.flagged ? "review" : "clear";
      totals[x.status]++;
    }
    for (const f of findings)
      f.hidden =
        f.a.some((x) => bins.get(x.k).status === "hidden") ||
        f.b.some((x) => bins.get(x.k).status === "hidden");
    findings.sort((u, v) => Number(v.hidden) - Number(u.hidden));
    const priority = { hidden: 0, visible: 1, review: 2, clear: 3 };
    const groups = [...bins.values()].sort((u, v) => priority[u.status] - priority[v.status]);
    if (n.some((x, i) => x !== exact + reviewRows[i]) || exact + findings.length !== pairs.size)
      throw Error("inconsistent row accounting");
    return { n, exact, reviewRows, tally, totals, groups, findings, distinct: pairs.size };
  }
  function details(result) {
    // Values are controlled enums and integer source positions. No input content.
    let lines = ["group,issue,fields,touches_hidden,side,csv_line"];
    result.findings.forEach((g, i) => {
      for (const side of ["a", "b"])
        for (const x of g[side]) {
          lines.push(
            [
              i + 1,
              g.issue,
              g.changed.join("+") || "NA",
              g.hidden ? 1 : 0,
              side.toUpperCase(),
              x.i,
            ].join(","),
          );
        }
    });
    return lines.join("\r\n") + "\r\n";
  }
  function summary({ n, distinct, exact, reviewRows, tally, totals, findings }) {
    return {
      rows: n,
      distinctKeys: distinct,
      exactPairs: exact,
      reviewRows,
      reviewKeys: findings.length,
      issues: tally,
      batchesByCurrency: totals,
    };
  }
  const api = Object.freeze({
    columns: Object.freeze(columns),
    read,
    fromBytes,
    compare,
    summary,
    display,
    details,
    Fault,
    maxRows,
    maxBytes,
  });
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.SameTotal = api;
})(globalThis);
