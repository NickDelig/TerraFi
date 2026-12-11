import { describe, expect, it } from "vitest";
import { computeScore } from "../scoring";
import { INITIAL_TRANSACTIONS, merchantById, snappiesFor, tierFor, esgCategory } from "../data";
import { projectScore, swapImpact } from "../forecast";

const buy = (merchantId: string, amount: number) => ({
  id: "x",
  merchantId,
  amount,
  date: "",
  method: "",
  isNew: true,
});

describe("Snappi V2 rules", () => {
  it("starts at 742 on the 0–1000 scale", () => {
    expect(computeScore(INITIAL_TRANSACTIONS)).toBe(742);
  });
  it("a €60 low-ESG purchase moves the score by less than 10 points", () => {
    const d = computeScore([...INITIAL_TRANSACTIONS, buy("fastfashion", 60)]) - 742;
    expect(d).toBeLessThan(0);
    expect(Math.abs(d)).toBeLessThan(10);
  });
  it("bigger purchases have more influence", () => {
    const small = 742 - computeScore([...INITIAL_TRANSACTIONS, buy("fastfashion", 20)]);
    const big = 742 - computeScore([...INITIAL_TRANSACTIONS, buy("fastfashion", 200)]);
    expect(big).toBeGreaterThan(small);
  });
  it("LOW-ESG purchases earn no Snappies; HIGH earns more than MEDIUM", () => {
    expect(snappiesFor(100, 28)).toBe(0);
    expect(snappiesFor(100, 82)).toBe(10);
    expect(snappiesFor(100, 55)).toBe(4);
  });
  it("Shell has one consistent category", () => {
    expect(merchantById("shell").esg).toBe(42);
    expect(esgCategory(merchantById("shell").esg)).toBe("MEDIUM");
  });
  it("forecast uses tier thresholds: month-end dip stays in IMPACT", () => {
    const end = projectScore(INITIAL_TRANSACTIONS, true, []);
    expect(end).toBeLessThan(742);
    expect(tierFor(end).id).toBe("IMPACT");
  });
  it("a swap improves the projection", () => {
    expect(swapImpact(INITIAL_TRANSACTIONS, true, [], "fashion")).toBeGreaterThan(0);
  });
});
