// Deterministic personal Impact Score. No visitor-clock dependency.
import { INITIAL_TRANSACTIONS, MERCHANTS, type Transaction } from "./data";

export const DEMO_DATE = "2026-10-01";
export const WINDOW_HISTORY_SPEND = 4800;
export const RECENT_BOOST = 1.5;
export const TARGET_INITIAL_SCORE = 742;
const DAY = 86400000;

function timestamp(iso: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(iso)) return NaN;
  const ms = Date.parse(`${iso}T00:00:00Z`);
  return Number.isFinite(ms) && new Date(ms).toISOString().slice(0, 10) === iso ? ms : NaN;
}

export function demoDateAfter(days: number) {
  return new Date(timestamp(DEMO_DATE) + days * DAY).toISOString().slice(0, 10);
}

/** Legacy mock labels map only to the fixed calendar, never the visitor's clock. */
export function transactionDate(tx: Transaction): string | undefined {
  if (tx.occurredOn !== undefined) return tx.occurredOn;
  if (tx.date === "Today" || tx.date === "Just now" || (tx.date === "" && tx.isNew))
    return DEMO_DATE;
  if (tx.date === "Yesterday") return demoDateAfter(-1);
  const match = /^(\d{1,2}) Sep$/.exec(tx.date);
  return match ? `2026-09-${(match[1] ?? "").padStart(2, "0")}` : undefined;
}

export function windowStart(asOf = DEMO_DATE) {
  const end = new Date(timestamp(asOf));
  if (!Number.isFinite(end.getTime())) throw new Error("Invalid demo date");
  const day = end.getUTCDate();
  end.setUTCDate(1);
  end.setUTCMonth(end.getUTCMonth() - 6);
  const last = new Date(Date.UTC(end.getUTCFullYear(), end.getUTCMonth() + 1, 0)).getUTCDate();
  end.setUTCDate(Math.min(day, last));
  return end.toISOString().slice(0, 10);
}

/** Calendar window is (six months before asOf, asOf], UTC dates inclusive at the end. */
export function eligibleTransactions(txs: Transaction[], asOf = DEMO_DATE) {
  const start = timestamp(windowStart(asOf));
  const end = timestamp(asOf);
  return txs.filter((tx) => {
    const date = transactionDate(tx);
    const time = date ? timestamp(date) : NaN;
    return (
      time > start &&
      time <= end &&
      Number.isFinite(tx.amount) &&
      tx.amount > 0 &&
      MERCHANTS.some((m) => m.id === tx.merchantId)
    );
  });
}

const weightOf = (tx: Transaction) => tx.amount * (tx.isNew ? RECENT_BOOST : 1);
const sums = (txs: Transaction[]) =>
  txs.reduce(
    (acc, tx) => {
      const merchant = MERCHANTS.find((m) => m.id === tx.merchantId);
      if (!merchant) return acc;
      const weight = weightOf(tx);
      return { w: acc.w + weight, ws: acc.ws + weight * merchant.esg };
    },
    { w: 0, ws: 0 },
  );
const initial = sums(eligibleTransactions(INITIAL_TRANSACTIONS));
const historyAverage =
  ((TARGET_INITIAL_SCORE / 10) * (WINDOW_HISTORY_SPEND + initial.w) - initial.ws) /
  WINDOW_HISTORY_SPEND;

// Explicit dated aggregate demo history, not real bank transactions or verified impact.
const HISTORY = [
  "2026-04-15",
  "2026-05-15",
  "2026-06-15",
  "2026-07-15",
  "2026-08-15",
  "2026-09-15",
];

export function computeScore(txs: Transaction[], asOf = DEMO_DATE) {
  const start = timestamp(windowStart(asOf));
  const end = timestamp(asOf);
  const historicalSpend =
    HISTORY.filter((date) => timestamp(date) > start && timestamp(date) <= end).length *
    (WINDOW_HISTORY_SPEND / HISTORY.length);
  const s = sums(eligibleTransactions(txs, asOf));
  const total = historicalSpend + s.w;
  if (total === 0) return 0;
  return Math.max(
    0,
    Math.min(1000, Math.round((10 * (historyAverage * historicalSpend + s.ws)) / total)),
  );
}

/** Recorded purchase mix, not CO2, social outcomes or the synthetic history aggregates. */
export function impactOverTime(txs: Transaction[]) {
  const eligible = eligibleTransactions(txs);
  return ["2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"].map((month) => {
    const purchases = eligible.filter((tx) => transactionDate(tx)?.startsWith(month));
    const total = purchases.reduce((sum, tx) => sum + tx.amount, 0);
    const high = purchases.reduce(
      (sum, tx) =>
        sum + ((MERCHANTS.find((m) => m.id === tx.merchantId)?.esg ?? 0) >= 70 ? tx.amount : 0),
      0,
    );
    return {
      month,
      total,
      count: purchases.length,
      highShare: total > 0 ? Math.round((high / total) * 100) : null,
    };
  });
}
