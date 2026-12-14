"use strict";
const assert = require("node:assert/strict"),
  path = require("node:path"),
  fs = require("node:fs");
const M = require("../src/math.js");
const root = path.dirname(__dirname);
const file = (k) => fs.readFileSync(path.join(root, k), "utf8");
const csv = (x) => M.parse(file("examples/" + x + ".csv"));
const a = M.plan(csv("answer-on-short")),
  b = M.plan(csv("answer-on-long"));
assert.deepEqual(
  [a.n, a.p, a.o, a.base, b.base, a.list, b.list],
  [2n, 256001n, 13000n, 4536024n, 6516024n, 6160020n, 6160020n],
);
assert.equal(M.discount(a, 80n).flip, true);
assert.equal(M.discount(b, 80n).flip, false);
assert.equal(M.dump(csv("boundary")), file("examples/summary.csv"));
assert.deepEqual(M.parse("\ufeff" + M.dump(csv("boundary")).replaceAll("\n", "\r\n")), csv("boundary"));
const invalid = [
  "",
  "prompt_tokens,completion_tokens\n",
  "input,output\n4,99",
  "prompt_tokens,completion_tokens,user\n1,3,5",
  ...[
    "0,0",
    "123,-1",
    "+.1,2",
    "005,3",
    "4e5,6",
    "1,2.3",
    "1,2,",
    "4,2\n1,2\n3,",
    "1,=7*3",
    "1,1000001",
    "1000001,1",
    '1,"4"',
    "0x22,6",
    "4_000,2",
  ].map((x) => M.rawHeader + "\n" + x),
  M.header + "\n1-128000,2,1,1\n128001-256000,0,0,0\n256001-1000000,0,0,0",
  M.header + "\n1-128000,2,2,1\n128001-256000,0,0,0",
  M.header + "\n1-128000,2,2,1\n128001-256000,0,0,0\n128001-256000,0,0,0",
  M.header + "\n1-128000,2,2,1\n128001-256000,0,0,1\n256001-1000000,0,0,0",
];
for (let source of invalid) assert.throws(() => M.parse(source));
for (const v of ["", "-10", "1.11000001", "1e5", "3,000", "5."]) assert.throws(() => M.amount(v));
assert.equal(M.amount("312.0000001"), 3120000001n);
const data = JSON.parse(file("study/results.json"));
const rates = file("study/cache.csv")
  .trim()
  .split("\n")
  .slice(1)
  .map((s) => s.split(","));
let cacheCount = 0,
  items = 0;
for (const section of ["outer", "including_nested"]) {
  for (const slice of ["base", "size_check"]) {
    const models = Object.values(data[section]).map((v) => {
      const w = v[slice];
      const bands = w.bands.map((b) => b.map(BigInt));
      assert.deepEqual(M.parse(M.dump(bands)), bands);
      const p = M.plan(bands);
      assert.equal(p.base, BigInt(w.prices.A.actual));
      assert.equal(p.list, BigInt(w.prices.R.actual));
      assert.equal(p.meanOld, BigInt(w.prices.A.mean));
      assert.equal(p.meanNew, BigInt(w.prices.R.mean));
      for (let [model, pct, key] of [
        ["P", 80n, "AP"],
        ["R", 100n, "AR"],
      ]) {
        const d = M.discount(p, pct);
        assert.equal(d.next, BigInt(w.prices[model].actual) * 100n);
        assert.equal(d.naiveNext, BigInt(w.prices[model].mean) * 100n);
        assert.equal(d.flip, w.comparisons[key].flip);
      }
      items++;
      return p;
    });
    for (let i = 0n; i <= 100n; i++) {
      const row = rates.find((r) => r[0] === section + "_" + slice && r[1] === i + "");
      const x = M.weekly(models, i);
      assert.deepEqual(
        [x.hits, x.minLong, x.maxLong, x.worst, x.best, x.base],
        row.slice(2, 8).map(BigInt),
      );
      assert.equal(x.threshold > x.maxLong ? "unreachable" : x.threshold + "", row[8]);
      cacheCount++;
    }
  }
}
let state = 94127;
function rnd(n) {
  state = (Math.imul(1664525, state) + 1013904223) >>> 0;
  return state % n;
}
let trials = 20000;
for (let i = 0; i < trials; i++) {
  const n = 1 + rnd(18),
    rows = [];
  let old = 0,
    after = 0,
    small = 0,
    large = 0,
    total = 0;
  for (let j = 0; j < n; j++) {
    const p = [1, 128000, 128001, 256000, 256001, 1000000, 1 + rnd(1000000)][rnd(7)],
      o = rnd(50000);
    rows.push(p + "," + o);
    old += p > 256000 ? 48 * p + 480 * o : p > 128000 ? 24 * p + 200 * o : 8 * p + 20 * o;
    after += p > 256000 ? 60 * p + 240 * o : 20 * p + 80 * o;
    if (p > 256000) large += p;
    else small += p;
    total += p;
  }
  const t = M.plan(M.parse(M.rawHeader + "\n" + rows.join("\n")));
  assert.equal(t.base, BigInt(old));
  assert.equal(t.list, BigInt(after));
  const hits = rnd(total + 1);
  const c = M.cache(t, BigInt(hits)),
    mi = Math.max(hits - small, 0),
    ma = Math.min(hits, large);
  const cost = (h) =>
    BigInt(
      (large - h) * 60 +
        12 * h +
        (small - hits + h) * 20 +
        (hits - h) * 4 +
        after -
        60 * large -
        20 * small,
    );
  assert.equal(c.worst, cost(mi));
  assert.equal(c.best, cost(ma));
  const chosen = mi + rnd(ma - mi + 1);
  assert.equal(M.known(c, BigInt(chosen)), cost(chosen));
  assert.throws(() => M.known(c, c.maxLong + 1n));
  if (c.threshold <= c.maxLong) {
    assert.ok(M.known(c, c.threshold) <= t.base);
    if (c.threshold !== c.minLong) assert.ok(M.known(c, c.threshold - 1n) > t.base);
  } else assert.ok(c.best > t.base);
}
assert.throws(() => M.pilot(1n, 1n, 1n, 0n, 0n, 1n, 0n));
assert.throws(() => M.cache(a, -1n));
assert.throws(() => M.cache(a, a.p + 1n));
assert.equal(M.pilot(10n, 2n, 0n, 0n, 20n, 15n, 9n).perDelta, null);
const test = M.pilot(100n, 10n, 5n, 80n, 300n, 296n, 120n);
assert.deepEqual(test.seconds, [14400n, 12000n]);
assert.equal(test.neither, 5n);
assert.ok(test.perDelta > 0n);
const huge = M.parse(
  M.header +
    "\n1-128000,0,0,0\n128001-256000,0,0,0\n256001-1000000,1000000000,1000000000000000,1000000000000000",
);
assert.equal(M.plan(huge).base, 528000000000000000n);
console.log({ items, cacheCount, trials, invalid: invalid.length });
