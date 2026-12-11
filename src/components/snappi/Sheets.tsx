import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { Check, Info, RotateCcw } from "lucide-react";
import {
  MERCHANTS,
  merchantById,
  esgCategory,
  snappiesFor,
  SNAPPIE_RATE,
  fmtEur,
  rewardReason,
  ESG_METHODOLOGY,
} from "@/lib/snappi/data";
import { computeScore } from "@/lib/snappi/scoring";
import { MerchantWhy } from "./MerchantWhy";
import { useSnappi } from "@/lib/snappi/store";
import { Sheet, EsgBadge, Progress, catText, catBg, MerchantAvatar } from "./ui";
import { cn } from "@/lib/utils";
import { InfoDisclosure } from "./InfoDisclosure";
import { Button } from "@/components/ui/button";
import { DemoTag } from "./ui";
import { useAi } from "./ai";

export function TxDetailSheet({ id, onClose }: { id: string | null; onClose: () => void }) {
  const { transactions } = useSnappi();
  const tx = transactions.find((t) => t.id === id);
  if (!tx)
    return (
      <Sheet open={false} onClose={onClose}>
        {null}
      </Sheet>
    );
  const m = merchantById(tx.merchantId);
  const cat = esgCategory(m.esg);
  const sn = snappiesFor(tx.amount, m.esg);
  // Same central algorithm as the dashboard: score with vs. without this purchase.
  const pts = computeScore(transactions) - computeScore(transactions.filter((t) => t.id !== tx.id));
  return (
    <Sheet open onClose={onClose} title="Transaction">
      <div className="flex flex-col items-center py-2 text-center">
        <MerchantAvatar name={m.name} score={m.esg} />
        <p className="mt-3 text-sm text-muted-foreground">{m.name}</p>
        <p className="text-4xl font-light tabular-nums">-{fmtEur(tx.amount)}</p>
        <p className="mt-1 text-xs text-muted-foreground">
          {tx.date} · {tx.method}
        </p>
      </div>

      <div className="mt-4 rounded-2xl border border-border bg-card p-4 bg-gradient-esg">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs uppercase tracking-wider text-muted-foreground">
              Company ESG Score
            </p>
            <p className="mt-1 text-3xl font-semibold">
              {m.esg}
              <span className="text-base text-muted-foreground"> / 100</span>
            </p>
          </div>
          <span
            className={cn("rounded-full px-3 py-1 text-xs font-bold text-background", catBg[cat])}
          >
            {cat}
          </span>
        </div>
        <div className="mt-2">
          <DemoTag />
          <MerchantWhy merchantId={m.id} className="mt-2" />
        </div>
      </div>

      <div className="mt-3 rounded-2xl border border-border bg-card p-4">
        <p className="text-sm font-medium">Your impact from this purchase</p>
        <div className="mt-3 grid grid-cols-2 gap-3">
          <div className="rounded-xl bg-surface p-3">
            <p className={cn("text-xl font-semibold", pts >= 0 ? "text-esg-high" : "text-esg-low")}>
              {pts >= 0 ? "+" : ""}
              {pts}
            </p>
            <p className="text-xs text-muted-foreground">Impact points</p>
          </div>
          <div className="rounded-xl bg-surface p-3">
            <p className="text-xl font-semibold text-accent">+{sn} 🌱</p>
            <p className="text-xs text-muted-foreground">Snappies</p>
          </div>
        </div>
        <InfoDisclosure label="Purchase breakdown" className="mt-2">
          <p>
            {rewardReason(tx.amount, m.esg)} Impact points show this purchase's effect on your
            six-month weighted score (0–1000).
          </p>
          <p>{ESG_METHODOLOGY.overall}</p>
          <p>{ESG_METHODOLOGY.source}</p>
          <p>{ESG_METHODOLOGY.certifications}</p>
        </InfoDisclosure>
      </div>
    </Sheet>
  );
}

const ACCOUNTS = ["Payments Account •• 8158", "Snappi Pay Later"];

export function PaySheet({
  open,
  initialMerchant,
  onClose,
}: {
  open: boolean;
  initialMerchant?: string | undefined;
  onClose: () => void;
}) {
  const { previewPurchase, addPurchase, score, paymentsBalance } = useSnappi();
  const [merchantId, setMerchantId] = useState(initialMerchant ?? "public");
  const [amount, setAmount] = useState("60");
  const [acct, setAcct] = useState(ACCOUNTS[0]);
  const [done, setDone] = useState<null | { snappies: number; esgDelta: number; amount: number }>(
    null,
  );

  useEffect(() => {
    if (open) {
      setDone(null);
      if (initialMerchant) setMerchantId(initialMerchant);
    }
  }, [open, initialMerchant]);

  const parsed = Number(amount.replace(",", "."));
  const amt = Number.isFinite(parsed) && parsed > 0 ? Math.round(parsed * 100) / 100 : 0;
  const m = merchantById(merchantId);
  const cat = esgCategory(m.esg);
  const p = previewPurchase(merchantId, amt);

  if (done)
    return (
      <Sheet open={open} onClose={onClose} title="">
        <div className="flex flex-col items-center py-6 text-center">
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
          <p className="mt-5 text-sm text-muted-foreground">Demo payment recorded</p>
          <p className="text-4xl font-light tabular-nums">{fmtEur(done.amount)}</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <span className="rounded-full bg-accent/15 px-4 py-2 text-sm font-semibold text-accent animate-in fade-in slide-in-from-bottom-2 delay-200 fill-mode-both">
              +{done.snappies} Snappies 🌱
            </span>
            <span
              className={cn(
                "rounded-full bg-surface px-4 py-2 text-sm font-semibold animate-in fade-in slide-in-from-bottom-2 delay-300 fill-mode-both",
                done.esgDelta >= 0 ? "text-esg-high" : "text-esg-low",
              )}
            >
              {done.esgDelta >= 0 ? "+" : ""}
              {done.esgDelta} Impact points
            </span>
          </div>
          <p className="mt-5 text-base font-medium">
            {done.snappies > 0 ? "Your Snappi Tree grew!" : "This purchase earns no Snappies."}
          </p>
          <div className="mt-6 grid w-full grid-cols-2 gap-3">
            <Link
              to="/snappies"
              onClick={onClose}
              className="rounded-full bg-surface py-3 text-sm font-semibold tap"
            >
              See my tree
            </Link>
            <Button
              variant="ghost"
              onClick={onClose}
              className="h-auto whitespace-normal rounded-full bg-primary py-3 text-sm font-semibold text-primary-foreground tap"
            >
              Done
            </Button>
          </div>
        </div>
      </Sheet>
    );

  return (
    <Sheet open={open} onClose={onClose} title="Pay">
      <div className="rounded-2xl bg-card p-4 text-center">
        <p className="text-xs uppercase tracking-wider text-muted-foreground">Amount</p>
        <div className="mt-1 flex items-center justify-center text-4xl font-light">
          <span className="text-muted-foreground">€</span>
          <input
            inputMode="decimal"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            className="w-36 bg-transparent text-center tabular-nums outline-none"
            aria-label="Amount"
          />
        </div>
      </div>

      <p className="mb-2 mt-4 text-xs uppercase tracking-wider text-muted-foreground">Merchant</p>
      <div className="flex gap-2 overflow-x-auto no-scrollbar pb-1">
        {MERCHANTS.map((x) => (
          <Button
            variant="ghost"
            key={x.id}
            onClick={() => setMerchantId(x.id)}
            className={cn(
              "hover:bg-transparent hover:text-foreground block h-auto shrink-0 whitespace-normal rounded-xl border px-3 py-2 text-left tap",
              x.id === merchantId ? "border-primary bg-primary/15" : "border-border bg-card",
            )}
          >
            <p className="text-sm font-medium">{x.name}</p>
            <p className={cn("text-[10px] font-semibold", catText[esgCategory(x.esg)])}>
              ESG {x.esg}/100 · {esgCategory(x.esg)}
            </p>
          </Button>
        ))}
      </div>

      <p className="mb-2 mt-4 text-xs uppercase tracking-wider text-muted-foreground">Pay with</p>
      <div className="grid grid-cols-2 gap-2">
        {ACCOUNTS.map((a) => (
          <Button
            variant="ghost"
            key={a}
            onClick={() => setAcct(a)}
            className={cn(
              "hover:bg-transparent hover:text-foreground block h-auto whitespace-normal rounded-xl border px-3 py-2.5 text-left text-xs tap",
              a === acct ? "border-primary bg-primary/15" : "border-border bg-card",
            )}
          >
            {a}
            {a === ACCOUNTS[0] && (
              <span className="block text-muted-foreground">{fmtEur(paymentsBalance)}</span>
            )}
          </Button>
        ))}
      </div>

      <div className="mt-4 rounded-2xl border border-border bg-card p-4 bg-gradient-esg">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-[11px] uppercase tracking-wider text-muted-foreground">
              Merchant ESG
            </p>
            <p className="text-2xl font-semibold">
              {m.esg}
              <span className="text-sm text-muted-foreground"> / 100</span>
            </p>
          </div>
          <span
            className={cn("rounded-full px-3 py-1 text-xs font-bold text-background", catBg[cat])}
          >
            {cat} ESG
          </span>
        </div>
        <div className="mt-3 grid grid-cols-2 gap-3">
          <div className="rounded-xl bg-surface/80 p-3">
            <p className="text-[11px] text-muted-foreground">You'll earn</p>
            <p className="text-lg font-semibold text-accent">+{p.snappies} Snappies</p>
            <p className="text-[10px] text-muted-foreground">
              {SNAPPIE_RATE[cat] ? `€${SNAPPIE_RATE[cat]} → 1 Snappie` : "LOW ESG: no Snappies"}
            </p>
          </div>
          <div className="rounded-xl bg-surface/80 p-3">
            <p className="text-[11px] text-muted-foreground">Your Impact Score / 1000</p>
            <p
              className={cn(
                "text-lg font-semibold",
                p.esgDelta >= 0 ? "text-esg-high" : "text-esg-low",
              )}
            >
              {p.esgDelta >= 0 ? "+" : ""}
              {p.esgDelta} points
            </p>
            <p className="text-[10px] text-muted-foreground">
              {score} → {score + p.esgDelta}
            </p>
          </div>
        </div>
        <div className="mt-2">
          <DemoTag />
          <MerchantWhy merchantId={merchantId} className="mt-2" />
        </div>
        <InfoDisclosure label="Payment & rewards details">
          <p>{rewardReason(amt, m.esg)}</p>
          <p>
            HIGH earns 1 Snappie per €10, MEDIUM 1 per €25, LOW none. Personal Impact Score is
            0–1000; merchant ESG is 0–100.
          </p>
          <p>
            Simulated purchase only; no real money moves. The payment records a purchase and awards
            eligible Snappies.
          </p>
        </InfoDisclosure>
      </div>

      <p className="mt-3 text-[11px] text-muted-foreground">
        {amt > paymentsBalance
          ? "Insufficient demo balance. Reduce the amount."
          : "Demo payment · no real money moves"}
      </p>
      <Button
        variant="ghost"
        disabled={amt <= 0 || amt > paymentsBalance}
        onClick={() => {
          const ev = addPurchase(merchantId, amt, acct);
          setDone({ snappies: ev.snappies, esgDelta: ev.esgDelta, amount: amt });
        }}
        className="mt-5 h-auto w-full whitespace-normal rounded-full bg-gradient-primary py-4 text-sm font-bold uppercase tracking-wider text-primary-foreground shadow-glow tap disabled:opacity-40"
      >
        Confirm demo payment
      </Button>
    </Sheet>
  );
}

export function DemoSheet({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { addPurchase, score, tier, snappies, reset, lastEarn } = useSnappi();
  const [merchantId, setMerchantId] = useState("ecowear");
  const [amount, setAmount] = useState(100);
  const m = merchantById(merchantId);
  const ai = useAi();
  return (
    <Sheet open={open} onClose={onClose} title="Demo mode">
      <p className="text-xs text-muted-foreground">Presenter controls · Demo data</p>
      <div className="mt-4 grid grid-cols-3 gap-2 text-center">
        <div className="rounded-xl bg-card p-3">
          <p className="text-xl font-semibold tabular-nums">{score}</p>
          <p className="text-[10px] text-muted-foreground">Impact Score / 1000</p>
        </div>
        <div className="rounded-xl bg-card p-3">
          <p className="text-sm font-bold pt-1">{tier.id}</p>
          <p className="text-[10px] text-muted-foreground pt-1">Tier</p>
        </div>
        <div className="rounded-xl bg-card p-3">
          <p className="text-xl font-semibold tabular-nums text-accent">
            {snappies.toLocaleString()}
          </p>
          <p className="text-[10px] text-muted-foreground">Snappies</p>
        </div>
      </div>

      <p className="mb-2 mt-4 text-xs uppercase tracking-wider text-muted-foreground">
        Quick scenarios
      </p>
      <div className="grid grid-cols-2 gap-2">
        <Button
          variant="ghost"
          onClick={() => addPurchase("ecowear", 100)}
          className="hover:bg-transparent hover:text-foreground block h-auto whitespace-normal rounded-xl border border-esg-high/40 bg-esg-high/10 p-3 text-left text-sm tap"
        >
          €100 · EcoWear
          <span className="block text-[11px] text-esg-high">
            ESG {merchantById("ecowear").esg} {esgCategory(merchantById("ecowear").esg)}
          </span>
        </Button>
        <Button
          variant="ghost"
          onClick={() => addPurchase("fastfashion", 100)}
          className="hover:bg-transparent hover:text-foreground block h-auto whitespace-normal rounded-xl border border-esg-low/40 bg-esg-low/10 p-3 text-left text-sm tap"
        >
          €100 · Fast Fashion
          <span className="block text-[11px] text-esg-low">
            ESG {merchantById("fastfashion").esg} {esgCategory(merchantById("fastfashion").esg)}
          </span>
        </Button>
        <Button
          variant="ghost"
          onClick={() => {
            for (let i = 0; i < 1; i++) addPurchase("public", 400);
          }}
          className="hover:bg-transparent hover:text-foreground block h-auto whitespace-normal rounded-xl border border-border bg-card p-3 text-left text-sm tap"
        >
          €400 · Public
          <span className="block text-[11px] text-muted-foreground">Push toward SUSTAINER</span>
        </Button>
        <Button
          variant="ghost"
          onClick={() => addPurchase("shell", 70)}
          className="hover:bg-transparent hover:text-foreground block h-auto whitespace-normal rounded-xl border border-esg-medium/40 bg-esg-medium/10 p-3 text-left text-sm tap"
        >
          €70 · Shell
          <span className="block text-[11px] text-esg-medium">
            ESG {merchantById("shell").esg} {esgCategory(merchantById("shell").esg)}
          </span>
        </Button>
      </div>

      <p className="mb-2 mt-4 text-xs uppercase tracking-wider text-muted-foreground">
        AI features
      </p>
      <div className="grid grid-cols-2 gap-2">
        <Button
          variant="ghost"
          onClick={() => {
            onClose();
            setTimeout(() => ai.setAlert(true), 250);
          }}
          className="hover:bg-transparent hover:text-foreground block h-auto whitespace-normal rounded-xl border border-primary/40 bg-primary/10 p-3 text-left text-sm tap"
        >
          Trigger Recommender Alert
          <span className="block text-[11px] text-primary-glow">Push a Smart Green Swap</span>
        </Button>
        <Button
          variant="ghost"
          onClick={() => {
            ai.setMonthEndDrop(true);
            onClose();
          }}
          className="hover:bg-transparent hover:text-foreground block h-auto whitespace-normal rounded-xl border border-esg-low/40 bg-esg-low/10 p-3 text-left text-sm tap"
        >
          Simulate Month-End Drop
          <span className="block text-[11px] text-esg-low">Negative forecast</span>
        </Button>
      </div>

      <p className="mb-2 mt-4 text-xs uppercase tracking-wider text-muted-foreground">
        Custom purchase
      </p>
      <select
        value={merchantId}
        onChange={(e) => setMerchantId(e.target.value)}
        className="w-full rounded-xl border border-border bg-card px-3 py-3 text-sm"
      >
        {MERCHANTS.map((x) => (
          <option key={x.id} value={x.id}>
            {x.name} — ESG {x.esg}
          </option>
        ))}
      </select>
      <div className="mt-3 flex items-center gap-3">
        <input
          type="range"
          min={5}
          max={500}
          step={5}
          value={amount}
          onChange={(e) => setAmount(+e.target.value)}
          className="flex-1 accent-primary"
        />
        <span className="w-16 text-right tabular-nums">€{amount}</span>
      </div>
      <div className="mt-2 flex items-center justify-between text-xs text-muted-foreground">
        <EsgBadge score={m.esg} /> <span>Earns +{snappiesFor(amount, m.esg)} Snappies</span>
      </div>
      <Button
        variant="ghost"
        onClick={() => addPurchase(merchantId, amount)}
        className="mt-3 h-auto w-full whitespace-normal rounded-full bg-primary py-3 text-sm font-semibold text-primary-foreground tap"
      >
        Add transaction
      </Button>

      {lastEarn && (
        <div
          key={lastEarn.key}
          className="mt-3 flex items-center gap-2 rounded-xl bg-surface p-3 text-xs animate-in fade-in"
        >
          <Check className="h-4 w-4 text-esg-high" /> {lastEarn.merchant} €{lastEarn.amount}:{" "}
          <span className="text-accent">+{lastEarn.snappies} Snappies</span>,
          <span className={lastEarn.esgDelta >= 0 ? "text-esg-high" : "text-esg-low"}>
            {lastEarn.esgDelta >= 0 ? "+" : ""}
            {lastEarn.esgDelta} ESG
          </span>
        </div>
      )}
      <Button
        variant="ghost"
        onClick={() => {
          reset();
          ai.resetAi();
        }}
        className="mt-4 flex h-auto w-full whitespace-normal items-center justify-center gap-2 py-2 text-xs text-muted-foreground tap"
      >
        <RotateCcw className="h-3.5 w-3.5" />
        Reset demo data
      </Button>
    </Sheet>
  );
}
