"use strict";
const assert = require("node:assert/strict");
const re = require("../src/math.js"),
  f = require("../src/fees.js");
const flags = { assignment: true, complete: true, costs: true, stable: true };
const bill = (patch = {}) => re.calculate("bill", { ...re.presets.bill, ...patch }).result;
const split = (patch = {}, checks = flags) =>
  re.calculate("split", { ...re.presets.split, ...patch }, checks).result;
const approx = (x, y, tolerance = 1e-7) => assert.ok(Math.abs(x - y) <= tolerance, String([x, y]));

const a = f.review(f.example, "3.5", "0", "gross");
assert.deepEqual(
  [a.total, a.diffs.length, a.above, a.below, a.gap, a.expected],
  [4, 2, 10, 10, 0, 350],
);
const b = f.review(f.example, "3.5", "0", "net");
assert.deepEqual(
  [b.variable, b.diffs.length, b.above, b.below, b.gap, b.expected],
  [350, 3, 45, 10, 35, 315],
);
assert.deepEqual(f.rows(b).split("\r\n").slice(1), [
  "1,87.50,52.50,35.00",
  "2,62.50,52.50,10.00",
  "3,95.00,105.00,-10.00",
  "",
]);
assert.equal(f.review("0.10,0,0.01", "5", "0", "gross").diffs.length, 0);
assert.equal(f.review("0.10,0.1,0.01", "5", "0", "net").expected, 0);
assert.equal(f.review("9\t2\t0.03\r\n9\t2\t0.03\r\n", "10", "0.03", "net").diffs.length, 0);
for (const bad of [
  "1,2,0",
  "1,1,0.005",
  "1,,3",
  "x,1,2",
  "1,0,=3",
  "0,0,-1",
  "",
  "1,0,0,",
  "1,0,0\n\n2,0,0",
  "1,0,0\n \n ",
  "-0,0,0",
  "1e2,0,0",
  "1,0,Infinity",
  "1,20.04,2",
  "1,0,2\n".repeat(20001),
])
  assert.ok(f.review(bad, "3", "0", "gross").error, bad.slice(0, 20));
for (const [rate, cap, base] of [
  ["3.141", "0", "gross"],
  ["101", "0", "gross"],
  ["10", "-1", "gross"],
  ["10", "0", "guess"],
])
  assert.ok(f.review("1,0,0", rate, cap, base).error);
assert.equal(f.review("0.1,0,0.01\n".repeat(20000), "5", "0", "gross").total, 20000);
assert.equal(f.review("900000000,0,0\n200000000,0,0", "5", "0", "gross").error, "length");

assert.deepEqual(
  [bill().cut, bill().net, bill().max, bill().need, bill().sales],
  [26.67, -150, 100, 2400, 9000],
);
assert.equal(bill({ share: "40" }).net, 300);
assert.equal(bill({ gross: "10600", share: "25" }).net, 0);
assert.equal(bill({ share: "100", margin: "1" }).max, null);
assert.equal(bill({ share: "100", margin: "1" }).short, true);
assert.equal(bill({ gross: "1000" }).cut, null);
assert.equal(bill({ variable: "0", fixed: "0" }).cut, 0);
assert.equal(bill({ variable: "0.01", fixed: "0", margin: "3" }).need, 0.34);
assert.equal(
  bill({
    gross: "0.01",
    refunds: "0",
    fixed: "0",
    variable: "0",
    ops: "0",
    share: "50",
    margin: "50",
  }).max,
  0,
);
for (const bad of [
  { fixed: "" },
  { gross: "00.1" },
  { refunds: "10001" },
  { ops: "-2" },
  { share: "1e2" },
  { margin: "0" },
  { margin: "101" },
  { fixed: "12,345" },
  { fixed: "1.234" },
  { ops: "0".repeat(25) },
])
  assert.equal(bill(bad), undefined);
assert.equal(split().est, 700);
approx(split().lo, -613.32212746594);
assert.equal(split().status, "across");
assert.equal(split({ td: "1.1", cd: "1.2" }).status, "above");
assert.equal(split({ ts: "10000" }).status, "below");
assert.equal(split({ ts: "-1.25", cs: "-1.25" }).est, -600);
assert.equal(split({ tn: "10000", ts: "10650", plan: "33.33" }).est, 700);
assert.equal(split({ ts: "10000" }).room, null);
for (const [p, err] of [
  [{ tn: "16000" }, "ratio"],
  [{ cn: "384" }, "small"],
  [{ td: "0" }, "variation"],
]) {
  const s = split(p);
  assert.ok(s.errors.includes(err));
  assert.equal(s.est, undefined);
}
for (const k of Object.keys(flags))
  assert.deepEqual(split({}, { ...flags, [k]: false }).errors, [k]);
for (const patch of [
  { plan: "0" },
  { plan: "100" },
  { tn: "0" },
  { cn: "4.2" },
  { ts: "Infinity" },
  { td: "1.0000001" },
  { cd: "-1" },
  { future: "1e3" },
])
  assert.equal(split(patch), undefined);

// Cross-check per-line cents and the reported floor using independent integer identities.
let seed = 20261214;
function next(n) {
  seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
  return seed % n;
}
const str = (n) => (n / 100).toFixed(2);
for (let i = 0; i < 10000; i++) {
  const gross = next(1500000) + 10000,
    refund = next(gross),
    m = next(10000) + 1,
    h = next(10001),
    fee = next(100000),
    fixed = next(30000),
    ops = next(20000),
    base = i % 2 ? "net" : "gross",
    cap = next(50000);
  const rate = next(10001),
    p = (base === "net" ? gross - refund : gross) * rate;
  const expected = Math.min(cap || Infinity, Math.floor(p / 10000) + (p % 10000 >= 5000 ? 1 : 0));
  const s = f.review([gross, refund, fee].map(str).join(","), str(rate), str(cap), base);
  assert.equal(Math.round(s.expected * 100), expected);
  const r = bill({
    gross: str(gross),
    refunds: str(refund),
    margin: str(m),
    variable: str(fee),
    fixed: str(fixed),
    ops: str(ops),
    share: str(h),
  });
  const combined = fee + fixed + ops;
  approx(r.net, (((gross - refund) * m * h) / 100000000 - combined) / 100);
  const floorReq = Math.round(r.need * 100),
    threshold = Math.round(r.cut * 100);
  assert.ok(floorReq * m >= combined * 10000 && (floorReq - 1) * m < combined * 10000);
  assert.ok(
    threshold * (gross - refund) * m >= combined * 1e8 &&
      (threshold - 1) * (gross - refund) * m < combined * 1e8,
  );
}
console.log(
  "Passed examples, limits, ratio, uncertainty and 10,000 paired fee / threshold checks.",
);
