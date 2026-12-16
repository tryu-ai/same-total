"use strict";
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {spawnSync} = require("node:child_process");
const {join} = require("node:path");
const root = join(__dirname, "..");
const run = (...args) => spawnSync(process.execPath, ["check.cjs", ...args], {encoding: "utf8", cwd: root});
const bill = "samples/bill.csv", users = "samples/teams.csv", detail = "samples/detail.csv";
const example = run(bill, users);
assert.equal(example.status, 0);
assert.match(example.stdout, /May,USD,A,15000000,47\.500000000000,10\.961538461538/);
assert.equal(example.stdout.split("\r\n").length, 4);
const pinned = run(bill, detail, "May", "A");
const e = JSON.parse(pinned.stdout);
assert.equal(e.min.cost.decimal, "30.600000000000");
assert.deepEqual(e.min, e.max);
assert.equal(e.counter, null);
const val = JSON.parse(run(bill, users, "May", "A").stdout);
assert.equal(val.min.cost.decimal, "3.000000000000");
assert.equal(val.max.cost.decimal, "37.500000000000");
assert.equal(val.counter.meter, "write");
assert.deepEqual(val.max.allocations[0].meter_counts, ["0", "15000000"]);
for (const opts of [[], ["unknown", users], [bill, bill], [bill, users, "May", "C"]]) {
  const bad = run(...opts);
  assert.equal(bad.status, 2);
  assert.equal(bad.stdout, "");
  assert(!bad.stderr.includes(root));
}
const text = f => readFileSync(join(root, f), "utf8");
const {audit} = require("../src/ledger.js");
const {table, witness} = require("../src/export.js");
const data = audit(text(bill) + "Jun,CNY,plain,20,0.000000000001\n",
                   text(users) + "Jun,one,11\nJun,two,9\n");
assert.equal(data.length, 2);
assert.deepEqual(witness(data[0], 0), val);
assert.equal(witness(data[1], 0).min.cost.denominator, "20000000000000");
assert.equal(table(data).trim().split("\n").length, 5);
console.log("CLI and reports OK");
