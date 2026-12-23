import { createContext, useContext, useMemo, useState, useEffect, type ReactNode } from "react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Sparkles, TrendingDown, TrendingUp, Zap, Shirt, X, ArrowRight } from "lucide-react";
import { useSnappi } from "@/lib/snappi/store";
import {
  esgCategory,
  fmtEur,
  merchantById,
  snappiesFor,
  tierFor,
  EXAMPLE_SAVINGS_BALANCE,
  EXAMPLE_LOAN_BALANCE,
} from "@/lib/snappi/data";
import { computeScore } from "@/lib/snappi/scoring";
import {
  forecastAt,
  planFor,
  projectScore,
  swapImpact,
  swapComparison,
  savePreference,
  SWAP_OPTIONS,
} from "@/lib/snappi/forecast";
import { Button } from "@/components/ui/button";
import { InfoDisclosure } from "./InfoDisclosure";
import { TierSummary } from "./TierSummary";
export { projectScore, swapImpact, planFor } from "@/lib/snappi/forecast";
import { DemoTag, Sheet, catText } from "./ui";
import { MerchantWhy } from "./MerchantWhy";
import { cn } from "@/lib/utils";
import { fetchSmartSwapPredictions, type SmartSwapPrediction } from "@/lib/snappi/ml";

/* Rule-based "AI" layer: forecast + swap suggestions. All values are simulated demo data,
 * and every score is calculated with the same central computeScore() as the dashboard. */

export type Swap = (typeof SWAP_OPTIONS)[number] & { icon: typeof Shirt };
export const SWAPS: Swap[] = SWAP_OPTIONS.map((s) => ({
  ...s,
  icon: s.id === "fashion" ? Shirt : Zap,
}));

interface AiCtx {
  monthEndDrop: boolean;
  setMonthEndDrop: (v: boolean) => void;
  applied: string[];
  applySwap: (id: string) => void;
  undoSwap: (id: string) => void;
  celebrate: Swap | null;
  closeCelebrate: () => void;
  alert: boolean;
  setAlert: (v: boolean) => void;
  resetAi: () => void;
}
const Ctx = createContext<AiCtx | null>(null);
export const useAi = () => {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAi outside provider");
  return c;
};

export function AiProvider({ children }: { children: ReactNode }) {
  const [monthEndDrop, setMonthEndDrop] = useState(false);
  const [applied, setApplied] = useState<string[]>([]);
  const [celebrate, setCelebrate] = useState<Swap | null>(null);
  const [alert, setAlert] = useState(false);
  const value: AiCtx = {
    monthEndDrop,
    setMonthEndDrop,
    applied,
    applySwap: (id) => {
      if (!SWAPS.some((s) => s.id === id) || applied.includes(id)) return; // no duplicate preference/claim
      setApplied((a) => savePreference(a, id));
      setCelebrate(SWAPS.find((s) => s.id === id) ?? null);
      setAlert(false);
    },
    undoSwap: (id) => setApplied((a) => a.filter((x) => x !== id)),
    celebrate,
    closeCelebrate: () => setCelebrate(null),
    alert,
    setAlert,
    resetAi: () => {
      setMonthEndDrop(false);
      setApplied([]);
      setCelebrate(null);
      setAlert(false);
    },
  };
  return (
    <Ctx.Provider value={value}>
      {children}
      <SwapAlertSheet />
      <CelebrateSheet />
    </Ctx.Provider>
  );
}

function useForecast() {
  const { score, paymentsBalance, transactions } = useSnappi();
  const { monthEndDrop, applied } = useAi();
  return useMemo(() => {
    const plan = planFor(monthEndDrop, applied);
    const data = Array.from({ length: 31 }, (_, d) => {
      const upto = plan.filter((p) => p.day <= d);
      const spent = upto.reduce((a, p) => a + p.amount, 0);
      return {
        day: d === 0 ? "Today" : `D${d}`,
        balance: Math.round((paymentsBalance - spent) * 100) / 100,
        esg: forecastAt(transactions, monthEndDrop, applied, d),
      };
    });
    const end = data.at(-1);
    if (!end) throw new Error("Missing forecast endpoint");
    return { data, end, net: end.esg - score, nowTier: tierFor(score), endTier: tierFor(end.esg) };
  }, [score, paymentsBalance, transactions, monthEndDrop, applied]);
}

export function ForecastToggle({
  mode,
  onChange,
}: {
  mode: "current" | "forecast";
  onChange: (m: "current" | "forecast") => void;
}) {
  return (
    <div className="relative mx-auto mt-5 grid w-fit grid-cols-2 rounded-full border border-border bg-card/70 p-1 text-xs font-semibold backdrop-blur">
      <span
        className={cn(
          "absolute inset-y-1 left-1 w-[calc(50%-4px)] rounded-full bg-gradient-primary shadow-glow transition-transform duration-300",
          mode === "forecast" && "translate-x-full",
        )}
      />
      {(["current", "forecast"] as const).map((m) => (
        <Button
          variant="ghost"
          key={m}
          onClick={() => onChange(m)}
          className={cn(
            "hover:bg-transparent hover:text-foreground relative z-10 flex items-center justify-center gap-1 px-4 py-1.5 transition-colors",
            mode === m ? "text-primary-foreground" : "text-muted-foreground",
          )}
        >
          {m === "forecast" && <Sparkles className="h-3 w-3" />}
          {m === "current" ? "Current" : "30-Day Forecast"}
        </Button>
      ))}
    </div>
  );
}

function forecastMessage(f: ReturnType<typeof useForecast>, monthEndDrop: boolean) {
  const { net, nowTier, endTier, end } = f;
  const tierDrop = endTier.min < nowTier.min;
  const tierUp = endTier.min > nowTier.min;
  const margin = end.esg - nowTier.min;
  if (tierDrop)
    return `${monthEndDrop ? "Month-end alert: " : ""}your score is projected to fall ${-net} points to ${end.esg}, below the ${nowTier.id} threshold (${nowTier.min}). You would move to ${endTier.id}: savings ${nowTier.savings.toFixed(2)}% → ${endTier.savings.toFixed(2)}%, loan ${nowTier.loan.toFixed(2)}% → ${endTier.loan.toFixed(2)}%.`;
  if (tierUp)
    return `Your score is projected to rise ${net} points to ${end.esg}, reaching ${endTier.id} (${endTier.min}+).`;
  if (net < 0)
    return `${monthEndDrop ? "Month-end alert: " : ""}your score is projected to dip ${-net} points to ${end.esg}. You stay in ${nowTier.id} (${nowTier.min}–${nowTier.max}), ${margin} points above the threshold, so savings and loan benefits do not change. A Smart Swap below can reduce the dip.`;
  if (net === 0)
    return `Your score is projected to stay at ${end.esg}, within ${nowTier.id} (${nowTier.min}–${nowTier.max}). Savings and loan benefits do not change.`;
  return `Your score is projected to rise ${net} points to ${end.esg}, staying in ${nowTier.id}. Savings and loan benefits do not change.`;
}

export function ForecastPanel() {
  const { score } = useSnappi();
  const { monthEndDrop } = useAi();
  const f = useForecast();
  const down = f.net < 0;
  const losesTier = f.endTier.min < f.nowTier.min;
  const lo = Math.min(score, ...f.data.map((d) => d.esg));
  const hi = Math.max(score, ...f.data.map((d) => d.esg));
  return (
    <div className="mx-4 mt-5 animate-in fade-in slide-in-from-bottom-3 duration-500">
      <div className="rounded-3xl border border-border bg-card/70 p-4 backdrop-blur-xl">
        <div className="flex items-center justify-between">
          <p className="text-[11px] font-medium tracking-wider text-muted-foreground">
            30-DAY FORECAST
          </p>
          <DemoTag />
        </div>
        <div className="mt-2 grid grid-cols-2 gap-3">
          <div>
            <p className="text-[11px] text-muted-foreground">Projected balance</p>
            <p className="text-lg font-semibold tabular-nums text-primary-glow">
              {fmtEur(f.end.balance)}
            </p>
          </div>
          <div>
            <p className="text-[11px] text-muted-foreground">Projected Impact Score / 1000</p>
            <p
              className={cn(
                "flex items-center gap-1 text-lg font-semibold tabular-nums",
                down ? "text-esg-low" : "text-esg-high",
              )}
            >
              {f.end.esg}
              {down ? <TrendingDown className="h-4 w-4" /> : <TrendingUp className="h-4 w-4" />}
              <span className="text-xs">
                {f.net >= 0 ? "+" : ""}
                {f.net}
              </span>
            </p>
            <p className="text-[10px] text-muted-foreground">
              Tier: {f.nowTier.id}
              {f.endTier.id !== f.nowTier.id ? ` → ${f.endTier.id}` : " (unchanged)"}
            </p>
          </div>
        </div>
        <div className="mt-2 h-44">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={f.data} margin={{ top: 8, right: 0, left: 0, bottom: 0 }}>
              <XAxis
                dataKey="day"
                tick={{ fontSize: 9, fill: "var(--muted-foreground)" }}
                interval={9}
                axisLine={false}
                tickLine={false}
              />
              <YAxis yAxisId="b" hide domain={["dataMin - 200", "dataMax + 200"]} />
              <YAxis yAxisId="e" hide orientation="right" domain={[lo - 10, hi + 10]} />
              <Tooltip
                contentStyle={{
                  background: "var(--card)",
                  border: "1px solid var(--border)",
                  borderRadius: 12,
                  fontSize: 11,
                }}
                labelStyle={{ color: "var(--muted-foreground)" }}
                formatter={(v, n) =>
                  n === "balance"
                    ? [fmtEur(Number(v)), "Balance"]
                    : [String(v), "Impact Score / 1000"]
                }
              />
              <Line
                yAxisId="b"
                type="stepAfter"
                dataKey="balance"
                stroke="var(--primary)"
                strokeWidth={2.5}
                dot={false}
                animationDuration={900}
              />
              <Line
                yAxisId="e"
                type="stepAfter"
                dataKey="esg"
                stroke={down ? "var(--esg-low)" : "var(--accent)"}
                strokeWidth={2.5}
                strokeDasharray="5 4"
                dot={false}
                animationDuration={900}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-1 flex justify-center gap-4 text-[10px] text-muted-foreground">
          <span className="flex items-center gap-1">
            <span className="h-0.5 w-4 rounded bg-primary" />
            Projected Balance
          </span>
          <span className="flex items-center gap-1">
            <span className={cn("h-0.5 w-4 rounded", down ? "bg-esg-low" : "bg-accent")} />
            Projected Impact Score
          </span>
        </div>
        <TierSummary score={score} projected={f.end.esg} />
        {f.nowTier.id !== f.endTier.id && (
          <p className="mt-2 text-[11px] font-medium text-esg-medium">
            Savings {f.nowTier.savings.toFixed(2)}% → {f.endTier.savings.toFixed(2)}% · Loan{" "}
            {f.nowTier.loan.toFixed(2)}% → {f.endTier.loan.toFixed(2)}%
          </p>
        )}
        {monthEndDrop && (
          <p className="mt-2 text-[11px] text-esg-medium">Month-end stress scenario</p>
        )}
        <InfoDisclosure label="Forecast details" className="mt-2">
          <p>{forecastMessage(f, monthEndDrop)}</p>
          <p>
            Rule-based demo, not an AI prediction. Fixed calendar: 1–31 Oct 2026. Includes expiring
            history and simulated upcoming payments; no income included.
          </p>
        </InfoDisclosure>
      </div>
    </div>
  );
}

function SwapBody({ s }: { s: Swap }) {
  const { transactions } = useSnappi();
  const { monthEndDrop, applied } = useAi();
  const from = merchantById(s.fromId);
  const to = merchantById(s.toId);
  const fc = esgCategory(from.esg),
    tc = esgCategory(to.esg);
  const impact = swapImpact(transactions, monthEndDrop, applied, s.id);
  const diff = s.toPrice - s.fromPrice;
  const comparison = swapComparison(transactions, monthEndDrop, applied, s.id);
  return (
    <>
      <div className="mt-3 flex flex-wrap items-center gap-2 text-sm font-medium">
        <span>
          {from.name}{" "}
          <span className={cn("text-[10px] font-bold", catText[fc])}>
            {from.esg}/100 {fc}
          </span>
        </span>
        <ArrowRight className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
        <span>
          {to.name}{" "}
          <span className={cn("text-[10px] font-bold", catText[tc])}>
            {to.esg}/100 {tc}
          </span>
        </span>
      </div>

      <div className="mt-2 grid grid-cols-2 gap-2 text-[11px]">
        <div className="rounded-lg bg-surface/80 p-2">
          <p className="text-muted-foreground">Price comparison</p>
          <p className="font-semibold tabular-nums">
            {fmtEur(s.fromPrice)} → {fmtEur(s.toPrice)}
          </p>
          <p className={diff > 0 ? "text-esg-medium" : "text-esg-high"}>
            {diff > 0 ? "Extra cost: " : "Saving: "}
            {fmtEur(Math.abs(diff))}
          </p>
        </div>
        <div className="rounded-lg bg-surface/80 p-2">
          <p className="text-muted-foreground">Purchase estimate</p>
          <p className="font-semibold text-esg-high">
            {impact >= 0 ? "+" : ""}
            {impact} Impact pts · forecast
          </p>
          <p className="text-accent">
            {snappiesFor(s.fromPrice, from.esg)} → {snappiesFor(s.toPrice, to.esg)} Snappies
          </p>
        </div>
      </div>
      <p className="mt-2 text-[11px] text-muted-foreground">
        Projected tier:{" "}
        {comparison.currentTier.id === comparison.afterTier.id
          ? `${comparison.afterTier.id} · benefits unchanged`
          : `${comparison.currentTier.id} → ${comparison.afterTier.id}`}
      </p>
      <InfoDisclosure label="Compare benefits" className="mt-1">
        <p className="font-semibold text-foreground">Illustrative annual banking comparison</p>
        <p>Suggestion for {s.what}; merchant ratings and prices are simulated demo data.</p>
        <p>
          Total extra forecast cost: {fmtEur(comparison.incrementalCost)}. Potential annual rate
          benefit vs forecast without this preference: {fmtEur(comparison.annualBenefit)} (savings{" "}
          {fmtEur(comparison.savingsBenefit)} + loan {fmtEur(comparison.loanBenefit)}).
        </p>
        <p>
          Assumes {fmtEur(EXAMPLE_SAVINGS_BALANCE)} savings and {fmtEur(EXAMPLE_LOAN_BALANCE)} loan
          held constant for one year, projected tiers held all year, simple rate differences, no
          fees, tax, repayments or compounding. One 30-day cost vs one annual illustration; not
          guaranteed or a break-even claim.
        </p>
        <p>
          {comparison.currentTier.id === comparison.afterTier.id
            ? "Your current tier does not change: savings/loan rates and benefits do not change."
            : `If purchased as projected: current ${comparison.currentTier.id} → projected ${comparison.afterTier.id}.`}
        </p>
        <p>
          {comparison.beforeTier.id === comparison.afterTier.id
            ? "With and without this preference the forecast tier is the same; incremental banking benefit is €0.00."
            : `Forecast tier: ${comparison.beforeTier.id} → ${comparison.afterTier.id}.`}
        </p>
        {monthEndDrop && (
          <p>
            The stress scenario switches all matching planned purchases; total cost differs from the
            single-purchase example above.
          </p>
        )}
        {s.id === "energy" && (
          <p>
            Energy suggestion is an illustrative spending substitution, not equivalent
            fuel/electricity products or a verified available offer.
          </p>
        )}
      </InfoDisclosure>
    </>
  );
}

function SwapCard({
  s,
  prediction,
  predictionLoading,
}: {
  s: Swap;
  prediction?: SmartSwapPrediction;
  predictionLoading: boolean;
}) {
  const { applied, applySwap, undoSwap } = useAi();
  const done = applied.includes(s.id);
  const I = s.icon;
  const from = merchantById(s.fromId);
  const fc = esgCategory(from.esg);

  return (
    <div className="relative w-[85%] shrink-0 snap-center overflow-hidden rounded-2xl border border-border bg-card/70 p-4 backdrop-blur-xl">
      <div className="flex items-center justify-between">
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/20 text-primary-glow">
          <I className="h-4 w-4" />
        </span>
        <span
          className={cn(
            "rounded-full bg-surface px-2 py-0.5 text-[10px] font-semibold",
            catText[fc],
          )}
        >
          {fc} ESG
        </span>
      </div>

      <SwapBody s={s} />
      <MerchantWhy merchantId={s.toId} className="mt-2" />

      {/* Machine Learning Prediction */}
      <div className="mt-3 rounded-xl border border-primary/20 bg-primary/5 p-3">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
            ML Acceptance Prediction
          </span>

          {predictionLoading ? (
            <span className="text-xs text-muted-foreground">Loading...</span>
          ) : prediction ? (
            <span className="text-lg font-bold tabular-nums text-primary-glow">
              {(prediction.acceptance_probability * 100).toFixed(1)}%
            </span>
          ) : (
            <span className="text-xs text-muted-foreground">Unavailable</span>
          )}
        </div>

        {prediction && (
          <p className="mt-1 text-[11px] text-muted-foreground">
            {prediction.predicted_acceptance
              ? "The model predicts this customer is likely to accept."
              : "The model predicts this customer is less likely to accept."}
          </p>
        )}

        <p className="mt-1 text-[9px] text-muted-foreground">
          Experimental model · Synthetic demo customer
        </p>
      </div>

      <Button
        variant="ghost"
        onClick={() => (done ? undoSwap(s.id) : applySwap(s.id))}
        className={cn(
          "mt-3 w-full rounded-full py-2.5 text-xs font-bold uppercase tracking-wider tap",
          done
            ? "bg-esg-high/15 text-esg-high"
            : "bg-gradient-primary text-primary-foreground shadow-glow",
        )}
      >
        {done ? "✓ Preference saved · Undo" : "Save to Forecast"}
      </Button>

      <p className="mt-1.5 text-center text-[10px] text-muted-foreground">
        Forecast only · not a purchase · no points awarded
      </p>
    </div>
  );
}

export function SmartSwaps() {
  const [predictions, setPredictions] = useState<SmartSwapPrediction[]>([]);
  const [predictionLoading, setPredictionLoading] = useState(true);

  useEffect(() => {
    let active = true;

    fetchSmartSwapPredictions()
      .then((result) => {
        if (active) {
          setPredictions(result.predictions);
        }
      })
      .catch((error: unknown) => {
        console.error("Could not load ML predictions:", error);
      })
      .finally(() => {
        if (active) {
          setPredictionLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <div className="mb-3 mt-7 flex items-center justify-between">
        <h2 className="flex items-center gap-1.5 text-base font-semibold">
          <Sparkles className="h-4 w-4 text-primary-glow" />
          Smart Swaps
        </h2>
        <DemoTag />
      </div>

      <div className="-mx-4 flex snap-x snap-mandatory gap-3 overflow-x-auto no-scrollbar px-4">
        {SWAPS.map((s) => (
          <SwapCard
            key={s.id}
            s={s}
            prediction={predictions.find((p) => p.swap_id === s.id)}
            predictionLoading={predictionLoading}
          />
        ))}
      </div>
    </>
  );
}

function SwapAlertSheet() {
  const { alert, setAlert, applySwap, applied } = useAi();
  const s = SWAPS.find((option) => !applied.includes(option.id)) ?? SWAPS[0];
  if (!s || !alert) return null;
  return (
    <div className="absolute inset-x-3 top-3 z-50 max-h-[calc(100%-24px)] overflow-y-auto animate-in fade-in slide-in-from-top-4 duration-500">
      <div className="rounded-2xl border border-primary/40 bg-card/90 p-4 shadow-glow backdrop-blur-xl">
        <div className="flex items-start gap-3">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-primary text-primary-foreground">
            <Sparkles className="h-4 w-4" />
          </span>
          <div className="flex-1">
            <p className="text-[10px] font-semibold tracking-wider text-primary-glow">
              SNAPPI · SIMULATED SMART SWAP
            </p>
            <SwapBody s={s} />
          </div>
          <Button
            variant="ghost"
            aria-label="Dismiss"
            onClick={() => setAlert(false)}
            className="text-muted-foreground tap"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>
        <Button
          variant="ghost"
          disabled={applied.includes(s.id)}
          onClick={() => applySwap(s.id)}
          className="mt-3 w-full rounded-full bg-gradient-primary py-2.5 text-xs font-bold uppercase tracking-wider text-primary-foreground tap disabled:opacity-50"
        >
          {applied.includes(s.id) ? "Preference already saved" : "Save to Forecast"}
        </Button>
        <p className="mt-2 text-[10px] text-muted-foreground">
          Forecast only · not a purchase · no points awarded
        </p>
      </div>
    </div>
  );
}

function CelebrateSheet() {
  const { celebrate, closeCelebrate } = useAi();
  return (
    <Sheet open={!!celebrate} onClose={closeCelebrate} title="">
      {celebrate && (
        <div className="relative flex flex-col items-center overflow-hidden py-6 text-center">
          <div className="flex h-20 w-20 items-center justify-center rounded-full bg-esg-high/15 shadow-leaf animate-in zoom-in">
            <svg viewBox="0 0 40 40" className="h-10 w-10">
              <path
                d="M10 21 l7 7 l14 -15"
                className="stroke-esg-high animate-check"
                strokeWidth="4"
                fill="none"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
          <p className="mt-5 text-sm text-muted-foreground">Preference saved (simulated)</p>
          <p className="text-xl font-semibold">
            {merchantById(celebrate.fromId).name} → {merchantById(celebrate.toId).name}
          </p>
          <div className="w-full text-left">
            <SwapBody s={celebrate} />
          </div>
          <p className="mt-3 text-xs text-muted-foreground">
            Forecast updated · not a purchase · no points awarded
          </p>
          <InfoDisclosure label="How saving works" className="mt-2">
            <p>
              This is a plan, not a purchase. Your 30-day forecast assumes the switch. Your current
              Impact Score, balance and Snappies stay unchanged. Use Pay to record a demo purchase.
              Undo restores the previous forecast.
            </p>
          </InfoDisclosure>
          <Button
            variant="ghost"
            onClick={closeCelebrate}
            className="mt-6 w-full rounded-full bg-primary py-3 text-sm font-semibold text-primary-foreground tap"
          >
            Done
          </Button>
        </div>
      )}
    </Sheet>
  );
}
