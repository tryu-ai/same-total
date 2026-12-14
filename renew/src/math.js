"use strict";

/* Money fields enter in whole currency units. Convert to cents before comparing
   thresholds. No parsing of grouping marks or automatic rounding of inputs. */
const Recheck = (() => {
  const rules = {
    amount: [0, 1000000000, 2],
    net: [-1000000000, 1000000000, 2],
    count: [1, 100000000, 0],
    margin: [0.01, 100, 2],
    share: [0, 100, 2],
    plan: [0.01, 99.99, 2],
    sd: [0, 10000000, 6],
  };
  const fields = {
    bill: {
      gross: "amount",
      refunds: "amount",
      margin: "margin",
      variable: "amount",
      fixed: "amount",
      ops: "amount",
      share: "share",
    },
    split: {
      tn: "count",
      ts: "net",
      td: "sd",
      cn: "count",
      cs: "net",
      cd: "sd",
      plan: "plan",
      future: "count",
      extra: "amount",
    },
  };
  const presets = {
    bill: {
      gross: "10000",
      refunds: "1000",
      margin: "25",
      variable: "350",
      fixed: "250",
      ops: "0",
      share: "20",
    },
    split: {
      tn: "20000",
      ts: "21300",
      td: "3.40",
      cn: "20000",
      cs: "20000",
      cd: "3.30",
      plan: "50",
      future: "20000",
      extra: "600",
    },
  };
  function read(kind, raw) {
    if (!Object.hasOwn(fields, kind) || !raw) throw Error("unknown worksheet");
    const values = {},
      bad = [];
    for (const [key, token] of Object.entries(fields[kind])) {
      const s = typeof raw[key] === "string" ? raw[key].trim() : "";
      const [min, max, places] = rules[token];
      const re = new RegExp(
        "^" +
          (min < 0 ? "-?" : "") +
          "[0-9]+" +
          (places ? "(?:\\.[0-9]{1," + places + "})?" : "") +
          "$",
      );
      if (s.length > 24 || !re.test(s) || Number(s) < min || Number(s) > max) bad.push(key);
      else values[key] = Number(s);
    }
    if (kind === "bill" && values.refunds > values.gross) bad.push("refunds");
    return bad.length ? { bad } : { values };
  }

  const cents = (x) => BigInt(Math.round(x * 100));
  const up = (n, d) => (n + d - 1n) / d;
  // floor in cents even for a negative number, used for upper limits.
  const floor = (n, d) => (n < 0n ? -up(-n, d) : n / d);
  const from = (n, d = 1n) => Number(n) / Number(d) / 100;
  function bill(v) {
    const sales = cents(v.gross) - cents(v.refunds);
    const other = cents(v.variable) + cents(v.ops);
    const fees = other + cents(v.fixed);
    const margin = cents(v.margin),
      pct = cents(v.share);
    const take = sales * margin * pct;
    const net = take - fees * 100000000n;
    const room = take - other * 100000000n;
    const need = up(fees * 10000n, margin);
    // Compare integers, quantize upward only when displaying a minimum.
    const cut = sales > 0n ? from(up(fees * 100000000n, sales * margin)) : null;
    return {
      sales: from(sales),
      fees: from(fees),
      need: from(need),
      cut,
      short: fees * 10000n > sales * margin,
      fraction: sales > 0n ? Number(fees * 10000n) / Number(sales * margin) : null,
      keep: from(take, 100000000n),
      net: from(net, 100000000n),
      max: room >= 0n ? from(room / 100000000n) : null,
      status: net > 0n ? "over" : net < 0n ? "under" : "equal",
      rate: sales > 0n ? (100 * Number(cents(v.variable))) / Number(sales) : null,
    };
  }
  const Z = 1.959963984540054;
  // df=1 chi-squared, p=.001. A flag calls for investigation, not data deletion.
  const CHI = 10.827566170662733;
  function split(v, attest) {
    const errors = [];
    const n = v.tn + v.cn,
      p = v.plan / 100;
    const score = (v.tn - n * p) ** 2 / (n * p * (1 - p));
    if (!attest?.assignment) errors.push("assignment");
    if (!attest?.complete) errors.push("complete");
    if (!attest?.costs) errors.push("costs");
    if (!attest?.stable) errors.push("stable");
    if (Math.min(n * p, n * (1 - p), v.cn, v.tn) < 500) errors.push("small");
    if (score >= CHI) errors.push("ratio");
    if (!v.td || !v.cd) errors.push("variation");
    const out = { errors, score, observed: (v.tn / n) * 100, tm: v.ts / v.tn, cm: v.cs / v.cn };
    if (errors.length) return out;
    const denom = BigInt(v.tn) * BigInt(v.cn);
    const diff = cents(v.ts) * BigInt(v.cn) - cents(v.cs) * BigInt(v.tn);
    const period = diff * BigInt(v.future);
    const delta = from(diff, denom);
    const se = Math.hypot(v.td / Math.sqrt(v.tn), v.cd / Math.sqrt(v.cn));
    const est = from(period - cents(v.extra) * denom, denom);
    const half = Z * se * v.future;
    const lo = est - half,
      hi = est + half;
    const limit = floor(period, denom);
    return {
      ...out,
      delta,
      se,
      est,
      lo,
      hi,
      room: limit >= 0n ? from(limit) : null,
      lowRoom: lo + v.extra,
      status: lo > 0 ? "above" : hi < 0 ? "below" : "across",
    };
  }
  function calculate(kind, raw, attest = {}) {
    const checked = read(kind, raw);
    if (checked.bad) return checked;
    return {
      ...checked,
      result: kind === "bill" ? bill(checked.values) : split(checked.values, attest),
    };
  }
  return Object.freeze({ calculate, presets, fields, rules });
})();
if (typeof module !== "undefined" && module.exports) module.exports = Recheck;
