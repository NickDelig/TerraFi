import { describe, expect, it } from "vitest";
import {
  INITIAL_TRANSACTIONS,
  esgCategory,
  merchantById,
  snappiesFor,
  tierStatus,
  type Transaction,
} from "../data";
import {
  computeScore,
  eligibleTransactions,
  impactOverTime,
  transactionDate,
  windowStart,
} from "../scoring";
import { forecastAt, planFor, projectScore, savePreference, swapComparison } from "../forecast";

const purchase = (occurredOn: string, amount = 60): Transaction => ({
  id: "test",
  merchantId: "fastfashion",
  amount,
  occurredOn,
  date: "",
  method: "",
  isNew: true,
});

describe("dated six-month score", () => {
  it("keeps the fixed initial score at 742 regardless of the visitor clock", () => {
    expect(computeScore(INITIAL_TRANSACTIONS)).toBe(742);
    expect(transactionDate(INITIAL_TRANSACTIONS[0] ?? purchase(""))).toBe("2026-10-01");
    expect(windowStart()).toBe("2026-04-01");
  });
  it("excludes transactions on or before the opening boundary", () => {
    expect(
      computeScore([...INITIAL_TRANSACTIONS, purchase("2026-04-01"), purchase("2026-03-31")]),
    ).toBe(742);
    expect(eligibleTransactions([purchase("2026-04-02")])).toHaveLength(1);
  });
  it("expires an eligible purchase when it reaches six months", () => {
    const tx = purchase("2026-04-02");
    expect(eligibleTransactions([tx], "2026-10-01")).toHaveLength(1);
    expect(eligibleTransactions([tx], "2026-10-02")).toHaveLength(0);
    expect(computeScore([tx], "2026-10-02")).toBe(computeScore([], "2026-10-02"));
  });
  it("excludes future, undated, invalid and non-positive purchases", () => {
    const invalid = [
      purchase("2026-10-02"),
      purchase("2026-02-30"),
      purchase(""),
      purchase("2026-10-01", -10),
      purchase("2026-10-01", Infinity),
      { ...purchase("2026-10-01"), merchantId: "unknown" },
    ];
    expect(eligibleTransactions(invalid)).toHaveLength(0);
    expect(computeScore([...INITIAL_TRANSACTIONS, ...invalid])).toBe(742);
  });
  it("expires synthetic history too and returns zero when there is no eligible history", () => {
    expect(computeScore(INITIAL_TRANSACTIONS, "2027-04-01")).toBe(0);
  });
  it("clamps calendar subtraction at a short month end", () => {
    expect(windowStart("2026-08-31")).toBe("2026-02-28");
  });
  it("always keeps the personal scale within 0–1000", () => {
    for (const merchantId of ["fastfashion", "ecowear"]) {
      const score = computeScore([{ ...purchase("2026-10-01", 1000000), merchantId }]);
      expect(score).toBeGreaterThanOrEqual(0);
      expect(score).toBeLessThanOrEqual(1000);
    }
  });
});

describe("tiers and rewards", () => {
  it.each([
    [399, 400],
    [599, 600],
    [799, 800],
  ])("crosses exactly at the tier boundary %i → %i", (current, projected) => {
    expect(tierStatus(current, projected).crossed).toBe(true);
    expect(tierStatus(current, projected).remaining).toBe(1);
    expect(tierStatus(projected, current).crossed).toBe(true);
  });
  it("keeps IMPACT benefits unchanged for a dip that does not cross 600", () => {
    const status = tierStatus(742, 730);
    expect(status.crossed).toBe(false);
    expect(status.current.savings).toBe(2.5);
    expect(status.forecast.loan).toBe(6);
    expect(status.remaining).toBe(58);
    expect(status.next?.min).toBe(800);
  });
  it("has no next threshold above SUSTAINER", () => {
    expect(tierStatus(1000).next).toBeUndefined();
    expect(tierStatus(1000).remaining).toBe(0);
  });
  it("keeps every demo merchant category consistent with its central rating", () => {
    expect(esgCategory(merchantById("shell").esg)).toBe("MEDIUM");
    expect(merchantById("shell").esg).toBe(42);
    expect(esgCategory(39)).toBe("LOW");
    expect(esgCategory(40)).toBe("MEDIUM");
    expect(esgCategory(69)).toBe("MEDIUM");
    expect(esgCategory(70)).toBe("HIGH");
  });
  it("earns HIGH 1/€10, MEDIUM 1/€25, LOW zero, without tier multipliers", () => {
    expect(snappiesFor(100, 70)).toBe(10);
    expect(snappiesFor(100, 40)).toBe(4);
    expect(snappiesFor(100, 39)).toBe(0);
    expect(snappiesFor(9.99, 70)).toBe(0);
    for (const amount of [0, 9.99, 10, 25, 60, 100, 250]) {
      expect(snappiesFor(amount, 70)).toBeGreaterThanOrEqual(snappiesFor(amount, 40));
      expect(snappiesFor(amount, 40)).toBeGreaterThanOrEqual(snappiesFor(amount, 39));
    }
  });
});

describe("forecast preferences and proxies", () => {
  it("starts at the current score and evaluates the forecast in its future window", () => {
    expect(forecastAt(INITIAL_TRANSACTIONS, false, [], 0)).toBe(742);
    expect(projectScore(INITIAL_TRANSACTIONS, false, [])).toBe(
      forecastAt(INITIAL_TRANSACTIONS, false, [], 30),
    );
  });
  it("deduplicates known preferences and rejects unknown IDs", () => {
    expect(savePreference(savePreference([], "fashion"), "fashion")).toEqual(["fashion"]);
    expect(savePreference([], "invalid")).toEqual([]);
  });
  it("prices only the matching planned purchases and reports zero benefit in the same tier", () => {
    const comparison = swapComparison(INITIAL_TRANSACTIONS, false, [], "fashion");
    expect(comparison.incrementalCost).toBe(12);
    expect(comparison.annualBenefit).toBe(0);
    expect(comparison.afterScore).toBeGreaterThan(comparison.beforeScore);
    expect(swapComparison(INITIAL_TRANSACTIONS, true, [], "fashion").incrementalCost).toBe(48);
    expect(swapComparison(INITIAL_TRANSACTIONS, false, [], "energy").incrementalCost).toBe(6);
  });
  it("does not mutate the base plan on save/undo", () => {
    const before = planFor(false, []);
    planFor(false, ["fashion"]);
    expect(planFor(false, [])).toEqual(before);
  });
  it("calculates annual euros only from a real projected tier crossing and example balances", () => {
    const txs = [
      ...INITIAL_TRANSACTIONS,
      { ...purchase("2026-10-01", 1870), merchantId: "ecowear" },
    ];
    const comparison = swapComparison(txs, false, [], "fashion");
    expect(comparison.beforeScore).toBe(792);
    expect(comparison.afterScore).toBe(800);
    expect(comparison.incrementalCost).toBe(12);
    expect(comparison.savingsBenefit).toBeCloseTo(8579.26 * 0.005);
    expect(comparison.loanBenefit).toBe(2500 * 0.005);
    expect(comparison.annualBenefit).toBeCloseTo(55.3963);
  });
  it("derives demo purchase-mix proxies, with no-data distinct from zero", () => {
    const rows = impactOverTime(INITIAL_TRANSACTIONS);
    expect(rows.find((row) => row.month === "2026-05")?.highShare).toBeNull();
    expect(rows.find((row) => row.month === "2026-10")?.highShare).toBe(100);
    expect(
      impactOverTime([purchase("2026-10-01")]).find((row) => row.month === "2026-10")?.highShare,
    ).toBe(0);
  });
});
