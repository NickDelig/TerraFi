import { tierStatus } from "@/lib/snappi/data";

export function TierSummary({ score, projected }: { score: number; projected?: number }) {
  const status = tierStatus(score, projected ?? score);
  return (
    <div className="mt-3 space-y-1 text-[11px] text-muted-foreground">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <span className="font-semibold text-foreground">{status.current.id}</span>
        <span>
          {status.next
            ? `${status.remaining} pts to ${status.next.id} · ${status.next.min}`
            : "Top tier · 0 pts remaining"}
        </span>
      </div>
      {projected !== undefined && (
        <p>
          {status.crossed
            ? `Projected: ${status.current.id} → ${status.forecast.id} · threshold ${status.forecast.min < status.current.min ? status.current.min : status.forecast.min}`
            : "No tier crossing · savings & loan benefits unchanged"}
        </p>
      )}
    </div>
  );
}
