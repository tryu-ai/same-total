#!/usr/bin/env node
"use strict";
// Redirect stdout to a new file. Diagnostics go to stderr.
const fs = require("node:fs");
const {TextDecoder} = require("node:util");
const {audit} = require("./src/ledger.js");
const {witness, table} = require("./src/export.js");
const args = process.argv.slice(2);
function read(path) {
  const stat = fs.statSync(path);
  if (!stat.isFile() || stat.size > 4500000) throw new Error();
  return new TextDecoder("utf-8", {fatal: true}).decode(fs.readFileSync(path));
}
if (![2, 4].includes(args.length)) {
  console.error("node check.cjs bill.csv teams.csv [pool team]");
  process.exitCode = 2;
} else {
  try {
    const data = audit(read(args[0]), read(args[1]));
    if (args.length === 2) {
      process.stdout.write(table(data));
    } else {
      const g = data.find(p => p.id === args[2]);
      const i = g ? g.teams.findIndex(t => t.name === args[3]) : -1;
      if (i < 0) {
        console.error("Select one existing pool and team.");
        process.exitCode = 2;
      } else {
        console.log(JSON.stringify(witness(g, i), null, 2));
      }
    }
  } catch (e) {
    console.error(e.zh ? e.message : "Could not process the two files. Check sizes, paths and UTF-8 encoding.");
    process.exitCode = 2;
  }
}
