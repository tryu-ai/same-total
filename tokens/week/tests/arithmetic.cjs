"use strict";
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const f = require("../src/compute.js");
const { UNIT: U } = f;
function load(name) {
  return fs.readFileSync(path.join(__dirname, "..", name), "utf8");
}
let K = 130421;
function sample(n) {
  K = (Math.imul(1664525, K) + 1013904223) >>> 0;
  return K % n;
}
const n = (x) => Number(x);
for (const k of ["money", "credits"]) {
  const raw = load("examples/" + k + ".csv");
  const ex = f.read("\ufeff" + raw.replace(/\n/g, "\r\n"));
  assert.equal(ex.k, k);
  assert.equal(f.csv(ex), raw);
  const w = f.summarize(ex);
  assert.ok(f.opposite(w.weekly.perUser, w.paired.perUser) === (k === "money"));
  for (const bad of [
    raw.replace("first", "second"),
    raw.replace("first,", "first, "),
    raw.replace("amount", "id"),
    raw.replace("units", "calls"),
    raw.replace("both_first", "both_second"),
    raw + "\n",
    raw.split("\n").slice(0, 4).join("\n"),
    raw.replace(k, "yuan"),
    raw.replace("second,", "second,\t"),
  ]) {
    assert.throws(() => f.read(bad));
  }
}
for (const s of [
  "00",
  "01",
  "+.1",
  "1.",
  "3,000",
  "-0",
  "-1",
  ".01",
  "1e1",
  "1.0000000000001",
  "1000000000001",
  "1000000000000.1",
  "００",
  "Infinity",
  " 1",
  "1 ",
  null,
  NaN,
  1,
])
  assert.throws(() => f.price(s));
for (const s of ["0", "0.000000000001", "1000000000000", "999999999999.999999999999"]) {
  assert.equal(f.plain(f.price(s)), s);
}
assert.equal(f.price("7.25") / 10n ** 10n, 725n);
const a = (i, j, k) => ({ a: BigInt(i), n: BigInt(j), m: BigInt(k) * U });
const zero = a(0, 0, 0);
const x = a(10, 40, 500),
  y = a(15, 51, 501);
const mustFail = (k, ...rows) => assert.throws(() => f.validate(k, rows));
mustFail("money", x, zero);
mustFail("money", x, y, a(2, 2, 1), a(1, 4, 4));
mustFail("money", x, y, a(2, 39, 2), a(2, 2, 1));
mustFail("money", x, y, a(1, 1, 501), a(1, 1, 51));
mustFail("credits", x, y, a(8, 14, 2), a(8, 29, 1));
mustFail("credits", a(4, 29, 0), y);
mustFail("money", x, x, a(10, 40, 499), x);
mustFail("money", x, y, a(0, 0, 1), zero);
mustFail("money", x, y, a(10, 39, 500), a(10, 40, 40));
mustFail("money", x, y, a(0, 4, 0), zero);
mustFail("money", x, y, a(11, 15, 50), a(11, 12, 21));
assert.equal(f.summarize(f.validate("money", [x, y, zero, zero])).paired, null);
assert.equal(f.summarize(f.validate("money", [x, y])).movement, null);
assert.equal(f.budget("money", a(1, 1, 0), 1n, 1n), null);
assert.equal(f.budget("credits", a(5, 29, 100), 5n, 1000n * U).count, 35n);
assert.throws(() => f.budget("money", x, 0n, U));
assert.ok(f.opposite({ diff: -5n, base: 100n }, { diff: 5n, base: 100n }, 5n));
assert.ok(!f.opposite({ diff: -5n, base: 101n }, { diff: 5n, base: 100n }, 5n));
let N = 0;
const sign = (v) => (v < 0 ? -1 : v > 0 ? 1 : 0);
for (const k of ["money", "credits"]) {
  for (let j = 0; j < 16000; j++) {
    const n0 = 1 + sample(90),
      n1 = 1 + sample(90),
      both = sample(Math.min(n0, n1) + 1);
    const gen = (l) => a(l, l * (1 + sample(k === "credits" ? 7 : 120)), l * sample(27));
    const h = gen(both),
      g = gen(both),
      p = gen(n0 - both),
      q = gen(n1 - both);
    const plus = (x, y) => ({ a: x.a + y.a, n: x.n + y.n, m: x.m + y.m });
    const A = plus(p, h),
      B = plus(q, g);
    const pack = f.validate(k, [A, B, h, g]);
    assert.deepEqual(f.read(f.csv(pack)), pack);
    const t = f.summarize(pack);
    const [[x, dx], [y, dy], [z, dz]] = t.pieces;
    assert.equal(x * dy * dz + y * dx * dz + z * dx * dy, (B.m - A.m) * dx * dy * dz);
    assert.equal(t.movement.only1 - t.movement.only0 + t.movement.shared, B.m - A.m);
    assert.equal(sign(t.weekly.perUser.diff), sign(n(B.m / U) / n1 - n(A.m / U) / n0));
    assert.equal(sign(t.weekly.perUnit.diff), sign(n(B.m / U) / n(B.n) - n(A.m / U) / n(A.n)));
    assert.equal(sign(t.weekly.intensity.diff), sign(n(B.n) / n1 - n(A.n) / n0));
    if (both > 0) assert.equal(sign(t.paired.perUser.diff), sign(g.m - h.m));
    const cap = BigInt(sample(5000)) * U,
      c = BigInt(sample(180) + 1);
    const b = f.budget(k, B, c, cap);
    if (B.m) {
      assert.ok(b.count * B.m <= cap * B.n);
      assert.ok((b.count + 1n) * B.m > cap * B.n || (k === "credits" && b.count === 7n * c));
      assert.equal(b.gap[0] + b.full[0], b.full[1] * cap);
    } else assert.equal(b, null);
    N++;
  }
}
const res = JSON.parse(load("../study/weeks.json"));
let signs = 0;
for (const t of ["base", "size"])
  for (const p of ["A", "R"]) {
    let dist = res[t][p],
      nOpp = [0, 0, 0],
      common = 0,
      flips = 0;
    const typed = (r) => ({ a: BigInt(r.active), n: BigInt(r.calls), m: BigInt(r.e7) * 100000n });
    for (let i = 0; i < 15; i++) {
      const v = dist.intervals[i],
        hit = v.common;
      const rows = dist.weekly.slice(i, i + 2).map(typed);
      if (hit) {
        rows.push(typed(hit.earlier), typed(hit.later));
        common++;
      }
      const s = f.summarize(f.validate("money", rows));
      for (const [id, orig] of [
        ["perUser", "active"],
        ["perUnit", "calls"],
        ["bill", "total"],
      ]) {
        assert.equal(sign(s.weekly[id].diff), v.signs[orig]);
        signs++;
        if (hit) {
          assert.equal(sign(s.paired[id].diff), hit.signs[orig]);
          signs++;
        }
      }
      nOpp.forEach((v, j) => {
        nOpp[j] += +f.opposite(s.weekly.perUnit, s.weekly.perUser, [0n, 1n, 5n][j]);
      });
      if (hit && f.opposite(s.weekly.perUser, s.paired.perUser)) flips++;
    }
    assert.equal(common, dist.counts.overall_common.n);
    assert.equal(flips, dist.counts.overall_common.opposite);
    assert.equal(nOpp[0], dist.counts.calls_active.opposite);
    if (p === "R") assert.deepEqual(nOpp, [5, 3, 1]);
    console.log(t, p, nOpp, common, flips);
  }
console.log(N, "paired synthetic cases;", signs, "direction checks");
