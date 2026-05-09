import { AlertTriangle, CalendarDays, CircleDollarSign, PiggyBank, ReceiptText } from "lucide-react";
import Charts from "./Charts.jsx";
import AnomalyCards from "./AnomalyCards.jsx";
import BudgetPlan from "./BudgetPlan.jsx";

export default function Dashboard({
  summary,
  transactions,
  charts,
  anomalies,
  budget,
  monthOptions,
  selectedMonth,
  onMonthChange,
  chartLoading
}) {
  const cards = [
    {
      label: "Total Income",
      value: formatRp(summary.total_income),
      icon: CircleDollarSign,
      color: "text-accent3"
    },
    {
      label: "Spent",
      value: formatRp(summary.total_expense),
      icon: ReceiptText,
      color: "text-accent2"
    },
    {
      label: "Saved",
      value: formatRp(summary.net_savings),
      icon: PiggyBank,
      color: "text-accent"
    },
    {
      label: "Anomaly",
      value: String(anomalies.length),
      icon: AlertTriangle,
      color: "text-amber-300"
    }
  ];

  return (
    <div className="mt-5 grid gap-5 lg:grid-cols-[240px_minmax(0,1fr)]">
      <aside className="h-fit rounded-lg border border-white/10 bg-surface p-4">
        <nav className="space-y-2 text-sm">
          <a href="#upload" className="block rounded-md px-3 py-2 text-text hover:bg-white/5">
            Upload
          </a>
          <a href="#charts" className="block rounded-md px-3 py-2 text-text hover:bg-white/5">
            Charts
          </a>
          <a href="#anomalies" className="block rounded-md px-3 py-2 text-text hover:bg-white/5">
            Anomalies
          </a>
          <a href="#budget" className="block rounded-md px-3 py-2 text-text hover:bg-white/5">
            Budget
          </a>
        </nav>

        <div className="mt-5 border-t border-white/10 pt-4">
          <label className="mb-2 flex items-center gap-2 text-sm font-medium text-text" htmlFor="month-select">
            <CalendarDays size={16} className="text-accent" aria-hidden="true" />
            Month
          </label>
          <select
            id="month-select"
            value={selectedMonth}
            onChange={(event) => onMonthChange(event.target.value)}
            className="h-10 w-full rounded-md border border-white/10 bg-bg px-3 text-sm text-text outline-none focus:border-accent"
          >
            <option value="all">All time</option>
            {monthOptions.map((month) => (
              <option key={month.month} value={month.month}>
                {month.month_label}
              </option>
            ))}
          </select>
          <p className="mt-3 text-xs leading-5 text-muted">{summary.period}</p>
          <p className="mt-2 text-xs leading-5 text-muted">{transactions.length} cleaned transactions</p>
        </div>
      </aside>

      <div className="min-w-0 space-y-5">
        <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {cards.map(({ label, value, icon: Icon, color }) => (
            <div key={label} className="rounded-lg border border-white/10 bg-surface p-4">
              <div className="flex items-center justify-between gap-3">
                <span className="text-sm text-muted">{label}</span>
                <Icon className={color} size={20} aria-hidden="true" />
              </div>
              <p className="mt-3 break-words text-2xl font-semibold tracking-normal">{value}</p>
            </div>
          ))}
        </section>

        <section id="charts" className="scroll-mt-24">
          <Charts charts={charts} loading={chartLoading} />
        </section>

        <section id="anomalies" className="scroll-mt-24">
          <AnomalyCards anomalies={anomalies} />
        </section>

        <section id="budget" className="scroll-mt-24">
          <BudgetPlan plan={budget} />
        </section>
      </div>
    </div>
  );
}

function formatRp(value) {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0
  }).format(value || 0);
}
