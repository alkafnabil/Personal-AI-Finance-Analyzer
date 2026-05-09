import { PiggyBank, Target } from "lucide-react";

export default function BudgetPlan({ plan }) {
  if (!plan) {
    return (
      <div className="rounded-lg border border-white/10 bg-surface p-4 text-sm text-muted">
        Budget recommendation belum tersedia.
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-white/10 bg-surface p-4">
      <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold">Budget Recommendations</h2>
          <p className="mt-1 text-sm leading-6 text-muted">{plan.summary}</p>
        </div>
        <span className="h-fit rounded-md border border-accent/50 px-3 py-1 text-sm text-accent">
          {plan.savings_rate_status}
        </span>
      </div>

      <div className="grid gap-3 md:grid-cols-2">
        <div className="rounded-lg border border-white/10 bg-bg p-4">
          <div className="flex items-center gap-2 text-sm text-muted">
            <PiggyBank size={18} className="text-accent3" aria-hidden="true" />
            Monthly savings target
          </div>
          <p className="mt-3 text-2xl font-semibold">{formatRp(plan.monthly_savings_target)}</p>
        </div>
        <div className="rounded-lg border border-white/10 bg-bg p-4">
          <div className="flex items-center gap-2 text-sm text-muted">
            <Target size={18} className="text-accent2" aria-hidden="true" />
            Emergency fund target
          </div>
          <p className="mt-3 text-2xl font-semibold">{formatRp(plan.emergency_fund_target)}</p>
        </div>
      </div>

      <div className="mt-4 grid gap-3 lg:grid-cols-2">
        {plan.recommendations?.map((item) => (
          <article key={item.category} className="rounded-lg border border-white/10 bg-bg p-4">
            <div className="flex items-start justify-between gap-3">
              <h3 className="text-sm font-semibold">{item.category}</h3>
              <span className="rounded-md bg-accent/15 px-2 py-1 text-xs text-accent">
                {formatRp(item.suggested_budget)}
              </span>
            </div>
            <p className="mt-2 text-sm text-muted">Current: {formatRp(item.current_spend)}</p>
            <p className="mt-3 text-sm leading-6 text-text/85">{item.tip}</p>
          </article>
        ))}
      </div>

      <div className="mt-4 rounded-lg border border-white/10 bg-bg p-4">
        <h3 className="text-sm font-semibold">Priority actions</h3>
        <div className="mt-3 grid gap-2 md:grid-cols-3">
          {plan.priority_actions?.map((action) => (
            <div key={action} className="rounded-md border border-white/10 px-3 py-2 text-sm text-text/85">
              {action}
            </div>
          ))}
        </div>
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
