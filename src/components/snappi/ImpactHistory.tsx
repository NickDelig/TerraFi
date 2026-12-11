import { useSnappi } from "@/lib/snappi/store";
import { fmtEur } from "@/lib/snappi/data";
import { impactOverTime } from "@/lib/snappi/scoring";
import { Progress, SectionTitle } from "./ui";
import { InfoDisclosure } from "./InfoDisclosure";

export function ImpactHistory() {
  const { transactions } = useSnappi();
  return (
    <section>
      <SectionTitle>Impact over time</SectionTitle>
      <p className="mb-3 text-[11px] text-muted-foreground">HIGH-rated spending · Demo proxy</p>
      <div className="space-y-3">
        {impactOverTime(transactions).map((row) => (
          <div key={row.month}>
            <div className="mb-1 flex justify-between text-[11px]">
              <span>
                {row.month} · {row.count} purchases · {fmtEur(row.total)}
              </span>
              <span>{row.highShare === null ? "No data" : `${row.highShare}% HIGH`}</span>
            </div>
            <Progress value={row.highShare ?? 0} />
          </div>
        ))}
      </div>
      <InfoDisclosure label="About this metric" className="mt-2">
        <p>
          Share of recorded spending at HIGH-rated demo merchants (ESG ≥ 70/100). Illustrative
          purchase-mix proxy only, not measured environmental or social impact. Excludes aggregate
          seeded history; no purchases means no data.
        </p>
      </InfoDisclosure>
    </section>
  );
}
