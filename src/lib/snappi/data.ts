// Demo data for the Snappi Climathon prototype. Edit freely — everything else is derived.

export type EsgCategory = "HIGH" | "MEDIUM" | "LOW";

export interface Merchant {
  id: string;
  name: string;
  category: string;
  esg: number; // 0–100
  e: number;
  s: number;
  g: number;
  description: string;
}

export const MERCHANTS: Merchant[] = [
  {
    id: "public",
    name: "Public",
    category: "Retail",
    esg: 82,
    e: 82,
    s: 78,
    g: 86,
    description: "Electronics & books retailer with audited supply-chain and recycling programmes.",
  },
  {
    id: "ab",
    name: "AB Vassilopoulos",
    category: "Supermarket",
    esg: 76,
    e: 74,
    s: 79,
    g: 75,
    description: "Supermarket chain with food-waste reduction and local sourcing targets.",
  },
  {
    id: "ecowear",
    name: "EcoWear",
    category: "Fashion",
    esg: 91,
    e: 93,
    s: 89,
    g: 90,
    description: "Certified organic and recycled-fibre clothing brand.",
  },
  {
    id: "greenbean",
    name: "Green Bean Café",
    category: "Coffee",
    esg: 84,
    e: 85,
    s: 86,
    g: 80,
    description: "Fair-trade coffee shop with compostable packaging.",
  },
  {
    id: "greenpower",
    name: "GreenPower Grid",
    category: "Energy",
    esg: 87,
    e: 94,
    s: 82,
    g: 84,
    description: "Renewable electricity supplier sourcing from wind and solar.",
  },
  {
    id: "shell",
    name: "Shell",
    category: "Energy",
    esg: 42,
    e: 30,
    s: 52,
    g: 44,
    description: "Fuel retailer transitioning part of its network to EV charging.",
  },
  {
    id: "generic",
    name: "Generic Market",
    category: "Retail",
    esg: 55,
    e: 50,
    s: 58,
    g: 57,
    description: "General retailer with limited sustainability disclosures.",
  },
  {
    id: "fastfashion",
    name: "Fast Fashion Store",
    category: "Fashion",
    esg: 28,
    e: 20,
    s: 30,
    g: 35,
    description: "High-volume fashion retailer with limited supply-chain transparency.",
  },
];

export const merchantById = (id: string) => {
  const merchant = MERCHANTS.find((m) => m.id === id);
  if (!merchant) throw new Error(`Unknown demo merchant: ${id}`);
  return merchant;
};

export const esgCategory = (score: number): EsgCategory =>
  score >= 70 ? "HIGH" : score >= 40 ? "MEDIUM" : "LOW";

/*
 * Snappies reward policy (demo):
 *   HIGH ESG (70–100): 1 Snappie per €10
 *   MEDIUM ESG (40–69): 1 Snappie per €25
 *   LOW ESG (0–39): no Snappies
 * Euros needed to earn 1 Snappie; 0 = not eligible.
 */
export const SNAPPIE_RATE: Record<EsgCategory, number> = { HIGH: 10, MEDIUM: 25, LOW: 0 };

export const snappiesFor = (amount: number, esg: number) => {
  if (!Number.isFinite(amount) || amount <= 0) return 0;
  const rate = SNAPPIE_RATE[esgCategory(esg)];
  return rate > 0 ? Math.floor(amount / rate) : 0;
};

export const rewardReason = (amount: number, esg: number) => {
  const cat = esgCategory(esg);
  const rate = SNAPPIE_RATE[cat];
  if (rate === 0) return `LOW-ESG merchants (score below 40) earn no Snappies.`;
  return `€${amount.toFixed(2)} ÷ €${rate} = ${snappiesFor(amount, esg)} Snappies, because this merchant is ${cat} ESG (1 Snappie per €${rate}).`;
};

export const ESG_METHODOLOGY = {
  E: "Environmental: emissions, energy use, waste and resource impact.",
  S: "Social: labour conditions, community impact and customer fairness.",
  G: "Governance: transparency, board oversight and business ethics.",
  overall: "Overall = average of E, S and G, rounded. HIGH ≥ 70, MEDIUM 40–69, LOW < 40.",
  source:
    "Simulated demo ratings created for this prototype. Not from an external ESG provider and not independently verified.",
  certifications:
    "External certification references: B Corp / EU Ecolabel — not connected / not verified in this demo.",
};

export interface Tier {
  id: "STARTER" | "GREEN" | "IMPACT" | "SUSTAINER";
  min: number;
  max: number;
  savings: number; // APY %
  loan: number; // %
  multiplier: string;
}

// DEMO rates only
export const BASE_SAVINGS = 2.0;
export const BASE_LOAN = 6.5;
export const EXAMPLE_SAVINGS_BALANCE = 8579.26;
export const EXAMPLE_LOAN_BALANCE = 2500;
export const TIERS: Tier[] = [
  { id: "STARTER", min: 0, max: 399, savings: 2.0, loan: 6.5, multiplier: "1.0×" },
  { id: "GREEN", min: 400, max: 599, savings: 2.25, loan: 6.25, multiplier: "1.1×" },
  { id: "IMPACT", min: 600, max: 799, savings: 2.5, loan: 6.0, multiplier: "1.25×" },
  { id: "SUSTAINER", min: 800, max: 1000, savings: 3.0, loan: 5.5, multiplier: "1.5×" },
];

export const tierFor = (score: number): Tier => {
  const bounded = Math.max(0, Math.min(1000, Math.round(score)));
  const tier = TIERS.find((t) => bounded >= t.min && bounded <= t.max);
  if (!tier) throw new Error("Invalid personal Impact Score");
  return tier;
};

export const tierStatus = (score: number, projected = score) => {
  const current = tierFor(score);
  const forecast = tierFor(projected);
  const next = TIERS[TIERS.indexOf(current) + 1];
  return {
    current,
    forecast,
    next,
    remaining: next ? Math.max(0, next.min - score) : 0,
    crossed: current.id !== forecast.id,
  };
};

export const TREE_STAGES = [
  { name: "Seed", min: 0 },
  { name: "Sprout", min: 200 },
  { name: "Young Tree", min: 500 },
  { name: "Growing Tree", min: 1000 },
  { name: "Full Tree", min: 2000 },
];

export const treeStage = (snappies: number) => {
  let idx = 0;
  TREE_STAGES.forEach((s, i) => {
    if (snappies >= s.min) idx = i;
  });
  const stage = TREE_STAGES[idx];
  if (!stage) throw new Error("Missing tree stage");
  return { idx, stage, next: TREE_STAGES[idx + 1] };
};

export interface Transaction {
  id: string;
  merchantId: string;
  amount: number;
  date: string; // label
  occurredOn?: string; // YYYY-MM-DD in the fixed demo calendar; date remains a display label
  method: string;
  isNew?: boolean;
}

export const INITIAL_TRANSACTIONS: Transaction[] = [
  {
    id: "t1",
    merchantId: "public",
    amount: 60,
    date: "Today",
    method: "Snappi Mastercard •• 8158",
  },
  {
    id: "t2",
    merchantId: "shell",
    amount: 70,
    date: "Yesterday",
    method: "Snappi Mastercard •• 8158",
  },
  { id: "t3", merchantId: "ab", amount: 45.2, date: "28 Sep", method: "Snappi Mastercard •• 8158" },
  { id: "t4", merchantId: "fastfashion", amount: 90, date: "26 Sep", method: "Snappi Pay Later" },
  {
    id: "t5",
    merchantId: "greenbean",
    amount: 12.4,
    date: "25 Sep",
    method: "Snappi Mastercard •• 8158",
  },
  { id: "t6", merchantId: "ecowear", amount: 120, date: "22 Sep", method: "Snappi Pay Later" },
  {
    id: "t7",
    merchantId: "generic",
    amount: 34.9,
    date: "20 Sep",
    method: "Snappi Mastercard •• 8158",
  },
];

export interface Reward {
  id: string;
  title: string;
  cost: number;
  emoji: string;
  note: string;
  featured?: boolean;
}

export const REWARDS: Reward[] = [
  {
    id: "tree",
    title: "Tree planting (demo)",
    cost: 300,
    emoji: "🌳",
    note: "Simulated redemption; no tree is planted",
    featured: true,
  },
  { id: "coffee", title: "Free coffee", cost: 250, emoji: "☕", note: "At Green Bean Café" },
  { id: "public5", title: "€5 Public voucher", cost: 500, emoji: "🛍️", note: "Online & in-store" },
  {
    id: "sustain10",
    title: "€10 sustainable shopping",
    cost: 900,
    emoji: "♻️",
    note: "EcoWear & partners",
  },
  {
    id: "travel20",
    title: "€20 travel voucher",
    cost: 1500,
    emoji: "🚆",
    note: "Rail & ferry partners",
  },
];

export const SCORE_HISTORY = [
  { m: "May", v: 655 },
  { m: "Jun", v: 671 },
  { m: "Jul", v: 668 },
  { m: "Aug", v: 690 },
  { m: "Sep", v: 704 },
];

export const fmtEur = (n: number) =>
  "€" + n.toLocaleString("en-IE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
