import { useState } from "react";
import { ChevronDown, Info } from "lucide-react";
import { ESG_METHODOLOGY, esgCategory, merchantById } from "@/lib/snappi/data";
import { Progress, catBg, catText } from "./ui";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

/** "Why this rating?" expandable panel. Reads only from the central merchant data. */
export function MerchantWhy({ merchantId, className }: { merchantId: string; className?: string }) {
  const [open, setOpen] = useState(false);
  const m = merchantById(merchantId);
  const cat = esgCategory(m.esg);
  return (
    <div className={className}>
      <Button
        variant="ghost"
        size="sm"
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen(!open);
        }}
        className="h-auto justify-start gap-1 whitespace-normal p-0 text-[11px] font-semibold text-primary-glow tap"
        aria-expanded={open}
      >
        <Info className="h-3 w-3" />
        Why this rating?
        <ChevronDown className={cn("h-3 w-3 transition-transform", open && "rotate-180")} />
      </Button>
      {open && (
        <div className="mt-2 rounded-xl border border-border bg-surface/80 p-3 text-left animate-in fade-in">
          <p className="mb-2 text-[11px] text-muted-foreground">
            Merchant ESG: 0–100 · simulated, not independently verified.
          </p>
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold">{m.name}</span>
            <span className={cn("font-bold", catText[cat])}>
              ESG {m.esg} · {cat}
            </span>
          </div>
          <p className="mt-2 text-[11px] text-muted-foreground">{m.description}</p>
          <div className="mt-2 space-y-2">
            {(
              [
                ["E", m.e],
                ["S", m.s],
                ["G", m.g],
              ] as const
            ).map(([k, v]) => (
              <div key={k}>
                <div className="mb-0.5 flex justify-between text-[11px]">
                  <span>{ESG_METHODOLOGY[k]}</span>
                  <span className="ml-2 tabular-nums">{v}</span>
                </div>
                <Progress value={v} barClass={catBg[esgCategory(v)]} className="h-1" />
              </div>
            ))}
          </div>
          <p className="mt-2 text-[10px] text-muted-foreground">{ESG_METHODOLOGY.overall}</p>
          <p className="mt-1 text-[10px] font-semibold text-esg-medium">
            Source: {ESG_METHODOLOGY.source}
          </p>
          <p className="mt-2 text-[10px] text-muted-foreground">{ESG_METHODOLOGY.certifications}</p>
        </div>
      )}
    </div>
  );
}
