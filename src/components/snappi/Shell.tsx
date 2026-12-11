import { useState, type ReactNode } from "react";
import { Link, useRouter } from "@tanstack/react-router";
import {
  ArrowLeft,
  CreditCard,
  Home,
  CalendarClock,
  ScanLine,
  Search,
  Sparkles,
  User,
} from "lucide-react";
import { SheetsContext } from "./sheets-context";
import { DemoSheet, PaySheet, TxDetailSheet } from "./Sheets";
import { AiProvider, useAi } from "./ai";
import { cn } from "@/lib/utils";
import { comingSoon } from "@/lib/snappi/toast";
import { Button } from "@/components/ui/button";
import { MERCHANTS, fmtEur, esgCategory } from "@/lib/snappi/data";
import { useSnappi } from "@/lib/snappi/store";
import { projectScore } from "@/lib/snappi/forecast";
import { useSheets } from "./sheets-context";
import { Sheet, EsgBadge } from "./ui";
import { InfoDisclosure } from "./InfoDisclosure";
import { TierSummary } from "./TierSummary";

export function Shell({ children }: { children: ReactNode }) {
  const [txId, setTxId] = useState<string | null>(null);
  const [pay, setPay] = useState<{ open: boolean; merchant?: string | undefined }>({ open: false });
  const [demo, setDemo] = useState(false);

  return (
    <SheetsContext.Provider
      value={{
        openTx: setTxId,
        openPay: (merchant) => setPay({ open: true, merchant }),
        openDemo: () => setDemo(true),
      }}
    >
      <div className="flex min-h-dvh items-center justify-center md:py-8">
        <div className="relative flex h-dvh w-full max-w-[430px] flex-col overflow-hidden bg-background md:h-[880px] md:rounded-[44px] md:border md:border-border md:shadow-glow">
          <AiProvider>
            <main className="flex-1 overflow-y-auto no-scrollbar pb-28">{children}</main>
            <BottomNav />
            <TxDetailSheet id={txId} onClose={() => setTxId(null)} />
            <PaySheet
              open={pay.open}
              initialMerchant={pay.merchant}
              onClose={() => setPay({ open: false })}
            />
            <DemoSheet open={demo} onClose={() => setDemo(false)} />
          </AiProvider>
        </div>
      </div>
    </SheetsContext.Provider>
  );
}

function BottomNav() {
  const items = [
    { to: "/", label: "Home", icon: Home },
    { to: "/cards", label: "Cards", icon: CreditCard },
    { to: "/pay-later", label: "Pay later", icon: CalendarClock },
  ] as const;
  return (
    <nav className="absolute inset-x-4 bottom-4 z-40 flex rounded-full border border-border bg-popover/85 p-1.5 backdrop-blur-xl">
      {items.map(({ to, label, icon: Icon }) => (
        <Link
          key={to}
          to={to}
          activeOptions={{ exact: true }}
          className="flex flex-1 flex-col items-center gap-0.5 rounded-full py-2 text-[11px] font-semibold text-foreground/80 transition-colors data-[status=active]:bg-gradient-primary data-[status=active]:text-primary-foreground"
        >
          <Icon className="h-5 w-5" strokeWidth={1.6} />
          {label}
        </Link>
      ))}
    </nav>
  );
}

export function TopBar() {
  const [panel, setPanel] = useState<"search" | "assistant" | null>(null);
  const [query, setQuery] = useState("");
  const s = useSnappi();
  const ai = useAi();
  const { openPay, openTx } = useSheets();
  const matches = MERCHANTS.filter((merchant) =>
    `${merchant.name} ${merchant.category} ${esgCategory(merchant.esg)}`
      .toLowerCase()
      .includes(query.trim().toLowerCase()),
  );
  const projected = projectScore(s.transactions, ai.monthEndDrop, ai.applied);
  return (
    <>
      <div className="flex items-center justify-between px-5 pt-5">
        <Link
          to="/profile"
          className="flex h-10 w-10 items-center justify-center rounded-full border border-border bg-card tap"
          aria-label="Profile"
        >
          <User className="h-5 w-5" strokeWidth={1.5} />
        </Link>
        <div className="flex items-center gap-2">
          {(
            [
              [Search, "Search"],
              [Sparkles, "AI assistant"],
              [ScanLine, "Scan"],
            ] as const
          ).map(([I, label]) => (
            <Button
              variant="ghost"
              size="icon"
              key={label}
              title={label === "Scan" ? "Scan — coming soon; camera not connected" : label}
              onClick={() =>
                label === "Search"
                  ? setPanel("search")
                  : label === "AI assistant"
                    ? setPanel("assistant")
                    : comingSoon("Scan — camera not connected")
              }
              className="flex h-10 w-10 items-center justify-center rounded-full bg-card/60 tap"
              aria-label={label}
            >
              <I className="h-5 w-5" strokeWidth={1.5} />
            </Button>
          ))}
        </div>
      </div>
      <Sheet
        open={panel === "search"}
        onClose={() => setPanel(null)}
        title="Search demo merchants & purchases"
      >
        <input
          aria-label="Search merchants"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Merchant, category or ESG group"
          className="w-full rounded-lg border border-border bg-card p-3 text-sm"
        />
        <div className="mt-3 space-y-2">
          {matches.map((merchant) => (
            <div key={merchant.id} className="border-b border-border py-2">
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm">{merchant.name}</span>
                <EsgBadge score={merchant.esg} />
              </div>
              <Button
                variant="ghost"
                size="sm"
                className="mt-1 text-primary-glow"
                onClick={() => {
                  setPanel(null);
                  openPay(merchant.id);
                }}
              >
                Pay (demo)
              </Button>
              {s.transactions
                .filter((tx) => tx.merchantId === merchant.id)
                .map((tx) => (
                  <Button
                    key={tx.id}
                    variant="ghost"
                    className="h-auto w-full justify-between whitespace-normal text-xs"
                    onClick={() => {
                      setPanel(null);
                      openTx(tx.id);
                    }}
                  >
                    <span>{tx.date} · Purchase</span>
                    <span>{fmtEur(tx.amount)}</span>
                  </Button>
                ))}
            </div>
          ))}
          {matches.length === 0 && (
            <p className="text-sm text-muted-foreground">
              No matching demo merchants or purchases.
            </p>
          )}
        </div>
        <InfoDisclosure label="About demo ratings" className="mt-2">
          <p>
            Merchant ratings are simulated, not independently verified. External certification
            sources are not connected in this demo.
          </p>
        </InfoDisclosure>
      </Sheet>
      <Sheet
        open={panel === "assistant"}
        onClose={() => setPanel(null)}
        title="Demo assistant · rule-based"
      >
        <p className="text-sm">
          Current Impact Score: {s.score} / 1000 · Snappies reward points: {s.snappies}
        </p>
        <TierSummary score={s.score} projected={projected} />
        <p className="mt-3 text-sm font-semibold">Projected Impact Score: {projected} / 1000</p>
        <InfoDisclosure label="About the assistant" className="mt-2">
          <p>
            This is a deterministic demo summary, not a live AI service or financial advice. Saved
            Smart Swaps affect only the simulated forecast; Pay records a demo purchase.
          </p>
        </InfoDisclosure>
        <Button
          className="mt-4 w-full rounded-full"
          onClick={() => {
            setPanel(null);
            openPay();
          }}
        >
          Open demo Pay
        </Button>
      </Sheet>
    </>
  );
}

export function SubHeader({ title, right }: { title: string; right?: ReactNode }) {
  const router = useRouter();
  return (
    <div className="sticky top-0 z-30 flex items-center gap-3 bg-background/85 px-4 py-4 backdrop-blur-xl">
      <button
        onClick={() => router.history.back()}
        className={cn("flex h-9 w-9 items-center justify-center rounded-full bg-card tap")}
        aria-label="Back"
      >
        <ArrowLeft className="h-4 w-4" />
      </button>
      <h1 className="flex-1 text-lg font-semibold">{title}</h1>
      {right}
    </div>
  );
}
