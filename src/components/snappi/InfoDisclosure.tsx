import { Info, ChevronDown } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

/** Native disclosure supports keyboard activation and starts closed without extra state. */
export function InfoDisclosure({
  label,
  children,
  className,
}: {
  label: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <details className={cn("group text-left", className)}>
      <summary className="flex min-h-9 w-fit cursor-pointer list-none items-center gap-1.5 rounded-md text-[11px] font-medium text-primary-glow outline-none focus-visible:ring-2 focus-visible:ring-ring [&::-webkit-details-marker]:hidden">
        <Info className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        {label}
        <ChevronDown
          className="h-3 w-3 shrink-0 transition-transform group-open:rotate-180"
          aria-hidden="true"
        />
      </summary>
      <div className="mt-1 space-y-3 border-l-2 border-border pl-3 text-xs leading-relaxed text-muted-foreground">
        {children}
      </div>
    </details>
  );
}
