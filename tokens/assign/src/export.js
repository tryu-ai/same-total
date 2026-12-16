"use strict";
// Sum intervals only across independent pools. Team endpoints inside a pool can conflict.
const BillReport = (() => {
  const api = typeof module !== "undefined" && module.exports ? require("./ledger.js") : OneBill;
  const {format, reduced} = api;
  const value = (n, d) => {
    const [numerator, denominator] = reduced(n, d);
    return {decimal: format(n, d, 12), numerator, denominator};
  };
  function table(groups) {
    const rows = [[
      "pool","currency","team","tokens","pool_cost","by_token_policy","own_min","own_max",
      "width","counter","width_upper_after_counter","partial_constraints","endpoint_scope"
    ]];
    for (const g of groups) {
      const n = x => format(x, g.denominator, 12);
      for (const r of g.results) {
        const t = g.teams[r.i];
        rows.push([g.id, g.currency, t.name, t.count, n(g.amount),
          format(r.proRata, g.denominator * g.total, 12), n(r.low), n(r.high), n(r.width),
          r.next ? g.bills[r.next.j].name : "", r.next ? n(r.next.after) : "",
          r.next ? (r.next.constrained ? "relaxed" : "exact") : "", "one-team-at-a-time"]);
      }
    }
    return rows.map(r => r.join(",")).join("\r\n") + "\r\n";
  }
  function witness(g, i) {
    const n = x => value(x, g.denominator);
    const record = g.results.find(r => r.i === i);
    const one = top => {
      const {matrix, costs} = g.endpoint(i, top, true);
      return {cost: n(costs[i]), allocations: g.teams.map((t, h) => ({
        team: t.name, meter_counts: matrix[h].map(String), cost: n(costs[h])
      }))};
    };
    return {
      format: "one-bill/1", pool: g.id, currency: g.currency,
      method: "A meter's listed charge is split linearly over its whole tokens. Fixed readings stay fixed. All other units are freely divisible into whole tokens across teams.",
      scope: "Two feasible allocations for the selected team. No inference about probabilities, causality or agreed policy.",
      total: n(g.amount), metered_tokens: String(g.total),
      meters: g.bills.map((b, j) => ({id: b.name, tokens: String(b.count), cost: n(g.price[j] * b.count)})),
      observations: g.teams.map(t => ({
        team: t.name, tokens: String(t.count),
        fixed_in_meter_order: t.fixed.map(x => x === null ? null : String(x))
      })),
      selected_team: g.teams[i].name, min: one(false), max: one(true),
      policy_by_total_quantity: value(record.proRata, g.denominator * g.total),
      counter: record.next ? {
        meter: g.bills[record.next.j].name, measure_for: g.teams[i].name,
        width_upper_bound_after_observation: n(record.next.after),
        bound: record.next.constrained ? "conservative" : "tight"
      } : null
    };
  }
  return {table, witness};
})();
if (typeof module !== "undefined" && module.exports) module.exports = BillReport;
