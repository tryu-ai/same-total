#!/usr/bin/env node
"use strict";
const fs = require("node:fs");
const api = require("./core.js");
const [a, b, output, ...tail] = process.argv.slice(2);
function file(p, side) {
  const f = fs.openSync(p, "r");
  try {
    const stat = fs.fstatSync(f);
    if (!stat.isFile() || stat.size > api.maxBytes) throw new api.Fault("size", side);
    const bytes = Buffer.alloc(stat.size);
    let offset = 0;
    while (offset < bytes.length) {
      const n = fs.readSync(f, bytes, offset, bytes.length - offset, null);
      if (n === 0) throw new api.Fault("read", side);
      offset += n;
    }
    if (fs.readSync(f, Buffer.alloc(1), 0, 1, null) !== 0) throw new api.Fault("read", side);
    return api.fromBytes(bytes, side);
  } finally {
    fs.closeSync(f);
  }
}
if (!a || !b || tail.length || (output && !["--rows", "--summary"].includes(output))) {
  process.stderr.write("node same-total.cjs A.csv B.csv [--summary | --rows]\n");
  process.exitCode = 2;
} else {
  try {
    const result = api.compare(file(a, "A"), file(b, "B"));
    process.stdout.write(
      output === "--rows"
        ? api.details(result)
        : JSON.stringify(api.summary(result), null, 2) + "\n",
    );
    process.exitCode = result.findings.length ? 1 : 0;
  } catch (e) {
    process.stderr.write((e instanceof api.Fault ? e.message : "Cannot compare files") + "\n");
    process.exitCode = 2;
  }
}
