const Meter = (() => {
  "use strict";
  const ids = ["1-128000", "128001-256000", "256001-1000000"];
  const min = [1n, 128001n, 256001n],
    max = [128000n, 256000n, 1000000n];
  const cap = 1000000000n;
  const rawHeader = "prompt_tokens,completion_tokens",
    header = "band,calls," + rawHeader;
  const original = [
      [8n, 20n],
      [24n, 200n],
      [48n, 480n],
    ],
    target = [
      [20n, 80n],
      [20n, 80n],
      [60n, 240n],
    ];
  const minB = (a, b) => (a < b ? a : b),
    maxB = (a, b) => (a > b ? a : b);
  const empty = () => ids.map(() => [0n, 0n, 0n]);
  function fail(code, line) {
    const error = new Error(code);
    error.code = code;
    error.line = line;
    throw error;
  }
  function integer(text, line, ceiling = 1000000000000000n) {
    if (!/^(?:0|[1-9]\d{0,15})$/.test(text)) fail("integer", line);
    const n = BigInt(text);
    if (n > ceiling) fail("range", line);
    return n;
  }
  function amount(text) {
    const m = /^(0|[1-9]\d{0,11})(?:\.(\d{1,7}))?$/.exec(text.trim());
    if (!m) fail("money");
    return BigInt(m[1]) * 10000000n + BigInt((m[2] || "").padEnd(7, "0"));
  }
  function valid(rows) {
    if (!Array.isArray(rows) || rows.length !== 3) fail("columns");
    let count = 0n;
    rows.forEach((row, i) => {
      if (row.length !== 3 || row.some((k) => typeof k !== "bigint" || k < 0n)) fail("columns", i + 2);
      const [n, p, o] = row;
      if (p < min[i] * n || p > max[i] * n || o > 1000000n * n) fail("sum", i + 2);
      count += n;
    });
    if (count === 0n) fail("empty");
    if (count > cap) fail("size");
    return rows;
  }
  function parse(source) {
    if (typeof source !== "string" || source.length > 4000000) fail("size");
    const data = empty(),
      seen = new Set();
    let format = "",
      steps = 0;
    const lines = source.replace(/^\uFEFF/, "").split(/\r?\n/);
    for (let j = 0; j < lines.length; j++) {
      const no = j + 1,
        raw = lines[j];
      if (!raw.trim()) continue;
      if (raw.length > 128) fail("width", no);
      const parts = raw.split(",").map((s) => s.replace(/^[ \t]+|[ \t]+$/g, ""));
      if (!format) {
        const name = parts.join(",");
        if (name === header) format = "summary";
        else if (name === rawHeader) format = "counts";
        else fail("header", no);
        continue;
      }
      if (format === "counts") {
        if (++steps > 200000) fail("size");
        if (parts.length !== 2) fail("columns", no);
        const [p, o] = parts.map((k) => integer(k, no, 1000000n));
        if (p === 0n) fail("range", no);
        const row = data[p <= 128000n ? 0 : p <= 256000n ? 1 : 2];
        row[0]++;
        row[1] += p;
        row[2] += o;
      } else {
        if (parts.length !== 4 || !ids.includes(parts[0])) fail("band", no);
        const i = ids.indexOf(parts[0]);
        if (seen.has(i)) fail("duplicate", no);
        seen.add(i);
        data[i] = parts.slice(1).map((x) => integer(x, no));
        const [n, p, o] = data[i];
        if (p < n * min[i] || p > n * max[i] || o > n * 1000000n) fail("sum", no);
      }
    }
    if (format === "summary" && seen.size !== 3) fail("missing");
    return valid(data);
  }
  function dump(t) {
    valid(t);
    return [header, ...t.map((v, i) => [ids[i], ...v].join(","))].join("\n") + "\n";
  }
  function quote(r, j, p, o) {
    return r[j][0] * p + r[j][1] * o;
  }
  function plan(t) {
    valid(t);
    let n = 0n,
      p = 0n,
      o = 0n,
      base = 0n,
      list = 0n;
    const bands = t.map(([count, prompt, out], i) => {
      n += count;
      p += prompt;
      o += out;
      const from = quote(original, i, prompt, out),
        to = quote(target, i, prompt, out);
      base += from;
      list += to;
      return { from, to };
    });
    const k = p <= n * 128000n ? 0 : p <= n * 256000n ? 1 : 2;
    const meanOld = quote(original, k, p, o),
      meanNew = quote(target, k, p, o);
    return {
      n,
      p,
      o,
      base,
      list,
      bands,
      meanOld,
      meanNew,
      short: p - t[2][1],
      long: t[2][1],
      positive: t.filter((x) => x[0] > 0n).length,
    };
  }
  function discount(t, pct) {
    if (typeof pct !== "bigint" || pct < 0n || pct > 100n) fail("percent");
    const previous = 100n * t.base,
      next = pct * t.list,
      naive = 100n * t.meanOld,
      naiveNext = pct * t.meanNew;
    return { previous, next, naive, naiveNext, flip: (next - previous) * (naiveNext - naive) < 0n };
  }
  function cache(t, hits) {
    if (typeof hits !== "bigint" || hits < 0n || hits > t.p) fail("hits");
    const minLong = maxB(0n, hits - t.short),
      maxLong = minB(t.long, hits);
    return finish(t.base, t.list, hits, minLong, maxLong);
  }
  function finish(base, list, hits, minLong, maxLong) {
    // Every short hit saves 16 ticks. A long hit saves an additional 32.
    const worst = list - 16n * hits - 32n * minLong,
      best = list - 16n * hits - 32n * maxLong;
    const threshold = maxB(minLong, (list - 16n * hits - base + 31n) / 32n);
    return { base, list, hits, minLong, maxLong, worst, best, threshold };
  }
  function weekly(plans, pct) {
    if (typeof pct !== "bigint" || pct < 0n || pct > 100n || !plans.length) fail("percent");
    let b = 0n,
      l = 0n,
      h = 0n,
      lo = 0n,
      hi = 0n;
    for (const t of plans) {
      const each = cache(t, (t.p * pct + 50n) / 100n);
      h += each.hits;
      lo += each.minLong;
      hi += each.maxLong;
      b += t.base;
      l += t.list;
    }
    return finish(b, l, h, lo, hi);
  }
  function known(e, longHits) {
    if (typeof longHits !== "bigint" || longHits < e.minLong || longHits > e.maxLong) fail("hitsLong");
    return e.list - 16n * e.hits - 32n * longHits;
  }
  function pilot(n, oldOnly, newOnly, both, oldFee, newFee, hour) {
    if (
      [n, oldOnly, newOnly, both, oldFee, newFee, hour].some((x) => typeof x !== "bigint" || x < 0n) ||
      n === 0n ||
      oldOnly + newOnly + both > n
    )
      fail("cases");
    const oldPassed = oldOnly + both,
      newPassed = newOnly + both;
    return {
      oldPassed,
      newPassed,
      neither: n - oldOnly - newOnly - both,
      unitOld: oldPassed ? [oldFee, oldPassed] : null,
      unitNew: newPassed ? [newFee, newPassed] : null,
      perDelta: oldPassed && newPassed ? newFee * oldPassed - oldFee * newPassed : null,
      seconds: oldFee > newFee && hour > 0n ? [(oldFee - newFee) * 3600n, n * hour] : null,
    };
  }
  return {
    ids,
    rawHeader,
    header,
    parse,
    dump,
    valid,
    plan,
    cache,
    known,
    weekly,
    discount,
    integer,
    amount,
    pilot,
  };
})();
if (typeof module !== "undefined" && typeof module.exports !== "undefined") module.exports = Meter;
