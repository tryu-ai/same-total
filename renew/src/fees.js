"use strict";
/* No headers, no IDs. Each nonempty line represents one independently priced
   order. Use row numbers only. Round once per line to the nearest cent, half up. */
const Charges = (() => {
  const example = "2500,1000,87.50\n1500,0,62.50\n3000,0,95\n3000,0,105";
  const cash = (s) => {
    if (!/^\d{1,10}(?:\.\d{1,2})?$/.test(s)) return null;
    const [whole, decimal = ""] = s.split(".");
    const v = BigInt(whole) * 100n + BigInt(decimal.padEnd(2, "0"));
    return v > 100000000000n ? null : v;
  };
  const review = (text, rate, cap, basis) => {
    if (
      typeof text !== "string" ||
      typeof rate !== "string" ||
      typeof cap !== "string" ||
      (basis !== "gross" && basis !== "net")
    )
      return { error: "spec" };
    const pct = cash(rate.trim()),
      limit = cash(cap.trim());
    if (pct === null || pct > 10000n || limit === null) return { error: "spec" };
    if (!text.trim() || text.length > 1000000) return { error: "length" };
    const lines = text.replace(/\r\n?/g, "\n").split("\n");
    if (lines.at(-1).trim() === "") lines.pop();
    if (lines.length > 20000) return { error: "length" };
    const totals = { gross: 0n, refunds: 0n, variable: 0n, expected: 0n, above: 0n, below: 0n };
    const diffs = [];
    for (let i = 0; i < lines.length; i++) {
      const parts = lines[i].trim().split(/[,\t]/);
      const [g, r, f] = parts.map((s) => cash(s.trim()));
      if (parts.length !== 3 || g === null || r === null || f === null || r > g)
        return { error: "line", row: i + 1 };
      const raw = ((basis === "gross" ? g : g - r) * pct + 5000n) / 10000n;
      const target = limit > 0n && raw > limit ? limit : raw;
      const gap = f - target;
      totals.gross += g;
      totals.refunds += r;
      totals.variable += f;
      totals.expected += target;
      if (gap > 0n) totals.above += gap;
      if (gap < 0n) totals.below -= gap;
      if (gap !== 0n)
        diffs.push({ row: i + 1, actual: Number(f), expected: Number(target), gap: Number(gap) });
    }
    if (Object.values(totals).some((x) => x > 100000000000n)) return { error: "length" };
    // The UI uses currency units. Preserve integer cents for CSV downloads.
    const summary = Object.fromEntries(
      Object.entries(totals).map(([k, v]) => [k, Number(v) / 100]),
    );
    return {
      ...summary,
      total: lines.length,
      diffs,
      gap: Number(totals.variable - totals.expected) / 100,
    };
  };
  // A signed number in fixed notation, no formulas or original strings.
  const rows = (r) =>
    [
      "line,billed_fee,formula_fee,billed_minus_formula",
      ...r.diffs.map((d) =>
        [d.row, ...[d.actual, d.expected, d.gap].map((n) => (n / 100).toFixed(2))].join(","),
      ),
    ].join("\r\n") + "\r\n";
  return Object.freeze({ example, review, rows });
})();
if (typeof module !== "undefined" && module.exports) module.exports = Charges;
