"use strict";
const test = require("node:test");
const A = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const r = require("../core.js");
const d = path.resolve(__dirname, ".."),
  file = (n) => path.join(d, "example-" + n + ".csv");
const sample = (n) => fs.readFileSync(file(n), "utf-8");
const h = r.columns.join(",") + "\n";
const pair = (a, b) => r.compare(h + a, h + b);
const base = "PO,T,usd,12.00";
const valid = h + base;
test("three kinds of invisible changes, one ordinary discrepancy and a control", () => {
  const result = r.compare(sample("a"), sample("b"));
  A.deepEqual(r.summary(result), {
    rows: [11, 11],
    distinctKeys: 11,
    exactPairs: 4,
    reviewRows: [7, 7],
    reviewKeys: 7,
    issues: { duplicate: 1, onlyA: 1, onlyB: 0, move: 2, amount: 3, currency: 0, multiple: 0 },
    batchesByCurrency: { hidden: 4, clear: 1, review: 0, visible: 1 },
  });
  const rows = r.details(result);
  A.equal(rows.trim().split("\n").length, 15);
  A.match(rows, /1,move,move,1,A,3/);
  A.doesNotMatch(rows, /P\d|T\d|[0-9]\.[0-9]|usd/i);
});
test("decimal, currency, column order, optional quotes and BOM", () => {
  let reordered =
    '\ufeff"net",currency,balance_transaction_id,"automatic_payout_id"\r\n"12",USD,"T",PO\r\n';
  A.equal(r.compare(valid, reordered).exact, 1);
  const x = pair("A,T1,EUR,0.1\nA,T2,EUR,0.2", "A,T1,eur,0.30\nA,T2,EUR,-0.00000000");
  A.equal(x.totals.hidden, 1);
  A.deepEqual(x.groups[0].total, ["0.3", "0.3"]);
  const y = pair("A,T,EUR,999999999999999999.12345678", "A,T,EUR,999999999999999999.12345677");
  A.equal(y.totals.visible, 1);
  A.equal(y.groups[0].total[0], "999999999999999999.12345678");
  A.equal(pair("A,T,EUR,0", "A,T,EUR,-0.0").exact, 1);
});
test("duplicated keys need review, even when both sides repeat the same values", () => {
  const both = base + "\n" + base;
  const x = pair(both, both);
  A.equal(x.totals.hidden, 0);
  A.equal(x.totals.review, 1);
  A.equal(x.reviewRows[0], 2);
  const z = pair(base + "\nQ,T,USD,12", base + "\nQ,J,USD,12");
  A.equal(z.totals.hidden, 1);
  A.equal(z.totals.review, 1);
  A.equal(z.exact, 0);
  A.equal(z.findings[0].hidden, true);
});
test("signed currencies and batch identity are always distinct", () => {
  const x = pair(base, "PO,T,EUR,12");
  A.equal(x.groups.length, 2);
  A.equal(x.tally.currency, 1);
  A.equal(pair(base, "PO,T,EUR,18").tally.multiple, 1);
  A.equal(pair(base, "po,T,USD,12").tally.move, 1);
  A.equal(pair(base, "PO,t,usd,12").totals.hidden, 1);
  const z = pair(base + "\nPO,U,USD,-12", "PO,V,USD,0");
  A.equal(z.totals.visible, 1);
  A.equal(z.totals.hidden, 0);
  A.equal(pair("constructor,constructor,USD,2", "constructor,constructor,USD,2").exact, 1);
});
test("never guess at malformed values, localized numbers or extra columns", () => {
  const cases = [
    "",
    h,
    valid + "\n\n",
    h + "a,b,c",
    h + "a,b,c,d,e",
    h + "A,T,USD, 12",
    h + "A,,USD,2",
    h + "A,T,USD,1e6",
    h + "A,T,USD,1.234567891",
    h + "A,T,USD,NaN",
    h + "A,T,C,0",
    h + "=cmd,T,USD,1",
    h + "+P,T,Eur,10",
    h + 'A,"T,USD,1',
    h + 'A,"T\n",USD,1',
    h + "A,张,USD,1",
    h + "A,T,USD,1\r",
    h + "A,T,USD,$1",
    h + "__proto__,T,USD,1",
    valid.replace("net", "currency"),
    valid.toUpperCase(),
    "a,b,c,notes,net\nA,T,USD,extra,1",
    h + "A,T,USD," + "1".repeat(19),
    h + 'A,T,USD,"1,000"',
  ];
  for (const bad of cases)
    A.throws(
      () => r.compare(valid, bad),
      (e) => e instanceof r.Fault && e.side === "B",
    );
  A.throws(
    () => r.fromBytes(Buffer.from([0xff, 0xfe]), "A"),
    (e) => e.code === "encoding",
  );
  A.throws(
    () => r.compare(h + (base + "\n").repeat(r.maxRows + 1), valid),
    (e) => e.code === "size",
  );
  A.throws(
    () => r.compare(valid, " ".repeat(r.maxBytes + 1)),
    (e) => e.code === "size",
  );
});
test("local CLI statuses and output contract", () => {
  const run = (...argv) =>
    spawnSync(process.execPath, [path.join(d, "same-total.cjs"), ...argv], { encoding: "utf8" });
  A.equal(run(file("a"), file("a")).status, 0);
  const alert = run(file("a"), file("b"));
  A.equal(alert.status, 1);
  A.equal(JSON.parse(alert.stdout).reviewKeys, 7);
  const csv = run(file("a"), file("b"), "--rows");
  A.equal(csv.status, 1);
  A.equal(csv.stdout, r.details(r.compare(sample("a"), sample("b"))));
  const invalid = run("private-name", file("b"));
  A.equal(invalid.status, 2);
  A.doesNotMatch(invalid.stderr, /private-name/);
  A.equal(run().status, 2);
  A.equal(run(file("a"), file("b"), "--bad").status, 2);
});
test("600 seeded comparisons against direct sorted multisets", () => {
  let seed = 1029;
  const rand = (n) => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) % n;
  for (let i = 0; i < 600; i++) {
    const gen = () =>
      Array.from({ length: rand(20) + 1 }, () => [
        "P" + rand(3),
        "T" + rand(11),
        ["GBP", "USD", "JPY"][rand(3)],
        rand(7) - 3,
      ]);
    const a = gen(),
      b = i % 5 ? gen() : a.slice().reverse();
    const csv = (s) => s.map((v) => v.join(",")).join("\n");
    const r1 = pair(csv(a), csv(b));
    const key = (v) => v[0] + "/" + v[2];
    const sum = (x) => x.reduce((s, v) => s + v[3], 0);
    let seen = 0;
    for (const bin of new Set(a.concat(b).map(key))) {
      const x = a.filter((v) => key(v) === bin),
        y = b.filter((v) => key(v) === bin);
      const visible = x.length !== y.length || sum(x) !== sum(y);
      const hidden = !visible && csv(x.sort()) !== csv(y.sort());
      const entry = r1.groups.find((v) => v.k === bin);
      A.equal(entry.status === "hidden", hidden);
      A.equal(entry.status === "visible", visible);
      seen++;
    }
    A.equal(seen, r1.groups.length);
    const inv = pair(csv(b), csv(a));
    A.deepEqual(inv.totals, r1.totals);
    A.equal(inv.exact, r1.exact);
  }
});
