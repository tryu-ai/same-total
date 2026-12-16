"use strict";
// Independent oracle for small tables. Try every nonnegative matrix with these margins.
const assert = require("node:assert/strict");
const {audit, setup, format, reduced, scale} = require("../src/ledger.js");
function* compositions(total, k, least) {
  if (k === 1) { if (total >= least) yield [total]; return; }
  for (let i = least; i <= total - least * (k - 1); ++i)
    for (const a of compositions(total - i, k - 1, least)) yield [i, ...a];
}
function* ways(c, q, i = 0) {
  if (i === q.length - 1) { yield [c]; return; }
  for (const row of compositions(q[i], c.length, 0)) {
    if (row.some((v, j) => v > c[j])) continue;
    for (const tail of ways(c.map((n, j) => n - row[j]), q, i + 1)) yield [row, ...tail];
  }
}
let seed = 217659, tables = 0, bad = 0, endpoints = 0, complete = 0, suggestions = 0;
const draw = n => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) % n);
function check(q, c, fixed, cases) {
  const currencies = [0n, 7n, 2n, 7n, 15n, 31n];
  const charges = c.map(() => currencies[draw(currencies.length)]);
  const g = {
    teams: q.map((v, h) => ({count: BigInt(v), fixed: fixed[h].map(u => u === null ? null : BigInt(u))})),
    bills: c.map((v, j) => ({count: BigInt(v), amount: charges[j] * scale}))
  };
  const ok = cases.filter(m => m.every((row, h) =>
    row.every((v, j) => fixed[h][j] === null || fixed[h][j] === v)));
  if (!ok.length) {
    assert.throws(() => setup(g), e => ["excess", "impossible"].includes(e.code));
    bad++; return;
  }
  tables++;
  const res = setup(g);
  const den = c.map(BigInt).reduce((a, b) => a * b);
  const amount = row => row.reduce((n, v, j) => n + BigInt(v) * charges[j] * (den / BigInt(c[j])), 0n);
  const width = xs => xs.reduce((a, b) => a > b ? a : b) - xs.reduce((a, b) => a < b ? a : b);
  const full = fixed.every(row => row.every(u => u === null));
  if (full) complete++;
  for (const {i, low, high, next} of res.results) {
    const all = ok.map(m => amount(m[i]));
    const lo = all.reduce((a, b) => a < b ? a : b);
    const hi = all.reduce((a, b) => a > b ? a : b);
    assert.equal(low * den, lo * res.denominator);
    assert.equal(high * den, hi * res.denominator);
    for (const top of [false, true]) {
      const e = res.endpoint(i, top, true);
      const matrix = e.matrix.map(row => row.map(Number));
      assert(ok.some(m => m.every((row, h) => row.every((v, j) => v === matrix[h][j]))));
      assert.equal(e.costs[i], top ? high : low);
      assert.equal(e.costs.reduce((a, b) => a + b), res.amount);
      endpoints++;
    }
    if (lo === hi) { assert(!next); continue; }
    const widths = c.map((_, j) => {
      const split = new Map();
      ok.forEach((m, k) => {
        const u = m[i][j];
        if (!split.has(u)) split.set(u, []);
        split.get(u).push(all[k]);
      });
      return [...split.values()].map(width).reduce((a, b) => a > b ? a : b);
    });
    const best = widths.reduce((a, b) => a < b ? a : b);
    if (!next) {
      if (full) assert.equal(hi - lo, best);
    } else {
      suggestions++;
      assert.equal(fixed[i][next.j], null);
      assert(widths[next.j] * res.denominator <= next.after * den);
      assert(next.after * den < (hi - lo) * res.denominator);
      if (!next.constrained) {
        assert.equal(best * res.denominator, next.after * den);
        assert.equal(widths[next.j], best);
      }
    }
  }
}
for (let total = 2; total <= 7; total++)
  for (let nr = 2; nr <= 3; nr++) for (let nc = 2; nc <= 3; nc++)
    for (const q of compositions(total, nr, 0))
      for (const c of compositions(total, nc, 1)) {
        const cases = [...ways(c, q)];
        for (const mode of [0, 1, 2, 3]) {
          const one = cases[draw(cases.length)];
          const fixed = one.map(row => row.map(v => mode && draw(7) < mode ? v : null));
          if (mode === 3) fixed[draw(nr)][draw(nc)] = draw(3);
          check(q, c, fixed, cases);
        }
      }
for (let k = 0; k < 850; k++) {
  const choose = it => {const a = [...it]; return a[draw(a.length)];};
  const q = choose(compositions(7, 4, 1));
  const c = choose(compositions(7, 4, 1));
  const cases = [...ways(c, q)];
  check(q, c, cases[draw(cases.length)].map(row => row.map(v => draw(6) < 2 ? v : null)), cases);
}
console.log({tables, bad, endpoints, complete, suggestions});
assert.deepEqual(reduced(10n, 16n), ["5", "8"]);
assert.equal(format(-15n, 1000n), "-0.02");
assert.equal(format(1n, 3n, 12), "0.333333333333");
const b = "pool,currency,meter,tokens,cost\np,USD,r,5,10\np,USD,w,3,60";
const u = "pool,team,tokens\np,A,2\np,B,6";
const test = (a, z, code) => assert.throws(() => audit(a, z), e => e.code === code);
test(b, u + "\np,B,0", "duplicate");
test(b, u.replace(",6", ",7"), "mismatch");
test(b, u.replace(",6", ",-6"), "counts");
test(b, u.replace(",6", ",6.01"), "counts");
test(b, u.replace(",6", ",06"), "counts");
test(b, u.replace(",6", ",=6"), "counts");
test(b, u.replace("A", "<A>"), "id");
test(b, u.replace("A", "x@y"), "id");
test(b, u.replace("A", "=cmd"), "id");
test(b.replace("p,USD,r", "p,CNY,r"), u, "currency");
test(b.replace("p,USD,r", "p,USD,W"), u, "duplicate");
test(b.replace("p,USD,r", "q,USD,r"), u, "pool");
test(b.replace(",60", ",-0.01"), u, "cost");
test(b.replace(",60", ",0.0000000000001"), u, "cost");
test(b, "pool,team,tokens,r,w\np,A,2,1,0\np,B,6,,", "impossible");
test(b, "pool,team,tokens,r\np,A,2,0\np,B,6,1", "impossible");
test(b, "pool,team,tokens,r\np,A,2,3\np,B,6,", "excess");
test(b, "pool,team,tokens,missing\np,A,2,0\np,B,6,", "meter");
test(b, "pool,team,tokens,r,R\np,A,2,,\np,B,6,,", "columns");
test(b, u.replace(",6", ",6,0"), "columns");
test(b, u.replace("\n", "\n\n"), "format");
assert.equal(audit("\ufeff" + b.replaceAll("\n", "\r\n") + "\r\n", u.replace(",A,", ',"甲",'))[0].teams[0].name, "甲");
const v = audit(b.replace("5,10", "100000000000000001,0.000000000001"),
    u.replace(",6", ",100000000000000002"))[0];
assert.equal(v.total, 100000000000000004n);
assert.equal(format(v.amount, v.denominator, 12), "60.000000000001");
console.log("input and precision checks OK");
