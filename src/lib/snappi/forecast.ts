import {
  EXAMPLE_LOAN_BALANCE,
  EXAMPLE_SAVINGS_BALANCE,
  merchantById,
  tierFor,
  type Transaction,
} from "./data";
import { computeScore, demoDateAfter } from "./scoring";

export const SWAP_OPTIONS = [
  {
    id: "fashion",
    fromId: "fastfashion",
    toId: "ecowear",
    fromPrice: 60,
    toPrice: 72,
    what: "your next clothing purchase",
  },
  {
    id: "energy",
    fromId: "shell",
    toId: "greenpower",
    fromPrice: 70,
    toPrice: 76,
    what: "your monthly energy spend",
  },
];
interface Planned {
  day: number;
  merchantId: string;
  amount: number;
  swapId?: string;
}
const BASE_PLAN: Planned[] = [
  { day: 4, merchantId: "ab", amount: 95 },
  { day: 8, merchantId: "shell", amount: 70, swapId: "energy" },
  { day: 12, merchantId: "greenbean", amount: 25 },
  { day: 18, merchantId: "fastfashion", amount: 60, swapId: "fashion" },
  { day: 22, merchantId: "generic", amount: 40 },
];
const MONTH_END_EXTRA: Planned[] = [
  { day: 26, merchantId: "fastfashion", amount: 180, swapId: "fashion" },
  { day: 28, merchantId: "shell", amount: 150, swapId: "energy" },
  { day: 29, merchantId: "generic", amount: 120 },
];
export function planFor(monthEndDrop: boolean, applied: string[]): Planned[] {
  return (monthEndDrop ? [...BASE_PLAN, ...MONTH_END_EXTRA] : BASE_PLAN).map((p) => {
    const sw = SWAP_OPTIONS.find((s) => s.id === p.swapId && applied.includes(s.id));
    return sw
      ? {
          ...p,
          merchantId: sw.toId,
          amount: Math.round(((p.amount * sw.toPrice) / sw.fromPrice) * 100) / 100,
        }
      : { ...p };
  });
}
export const plannedTransaction = (p: Planned, i: number): Transaction => ({
  id: `forecast-${i}`,
  merchantId: p.merchantId,
  amount: p.amount,
  date: `D${p.day}`,
  occurredOn: demoDateAfter(p.day),
  method: "Simulated forecast",
  isNew: true,
});
export function forecastAt(
  transactions: Transaction[],
  monthEndDrop: boolean,
  applied: string[],
  day: number,
) {
  const plan = planFor(monthEndDrop, applied).filter((p) => p.day <= day);
  return computeScore([...transactions, ...plan.map(plannedTransaction)], demoDateAfter(day));
}
export function projectScore(
  transactions: Transaction[],
  monthEndDrop: boolean,
  applied: string[],
) {
  return forecastAt(transactions, monthEndDrop, applied, 30);
}
export function swapImpact(
  transactions: Transaction[],
  monthEndDrop: boolean,
  applied: string[],
  id: string,
) {
  const without = applied.filter((a) => a !== id);
  return (
    projectScore(transactions, monthEndDrop, [...without, id]) -
    projectScore(transactions, monthEndDrop, without)
  );
}
export function savePreference(applied: string[], id: string) {
  return SWAP_OPTIONS.some((s) => s.id === id) && !applied.includes(id)
    ? [...applied, id]
    : applied;
}
export function swapComparison(
  transactions: Transaction[],
  monthEndDrop: boolean,
  applied: string[],
  id: string,
) {
  const without = applied.filter((a) => a !== id);
  const withSwap = savePreference(without, id);
  const beforeScore = projectScore(transactions, monthEndDrop, without);
  const afterScore = projectScore(transactions, monthEndDrop, withSwap);
  const beforeTier = tierFor(beforeScore),
    afterTier = tierFor(afterScore);
  const total = (ids: string[]) => planFor(monthEndDrop, ids).reduce((sum, p) => sum + p.amount, 0);
  const incrementalCost = Math.round((total(withSwap) - total(without)) * 100) / 100;
  const savingsBenefit = (EXAMPLE_SAVINGS_BALANCE * (afterTier.savings - beforeTier.savings)) / 100;
  const loanBenefit = (EXAMPLE_LOAN_BALANCE * (beforeTier.loan - afterTier.loan)) / 100;
  return {
    beforeScore,
    afterScore,
    beforeTier,
    afterTier,
    incrementalCost,
    savingsBenefit,
    loanBenefit,
    annualBenefit: savingsBenefit + loanBenefit,
    currentTier: tierFor(computeScore(transactions)),
  };
}
