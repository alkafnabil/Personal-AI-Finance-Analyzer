import { AlertTriangle, ShieldCheck } from "lucide-react";

export default function AnomalyCards({ anomalies }) {
  return (
    <div className="rounded-lg border border-white/10 bg-surface p-4">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold">Anomaly Detection</h2>
        <span className="rounded-md border border-white/10 px-2 py-1 text-xs text-muted">
          {anomalies.length} flagged
        </span>
      </div>

      {anomalies.length === 0 ? (
        <div className="flex items-center gap-3 rounded-lg border border-accent3/30 bg-accent3/10 p-4 text-sm text-text">
          <ShieldCheck className="shrink-0 text-accent3" size={20} aria-hidden="true" />
          Tidak ada transaksi anomali yang terdeteksi.
        </div>
      ) : (
        <div className="grid gap-3 xl:grid-cols-2">
          {anomalies.map((item) => (
            <article
              key={item.transaction_id}
              className="rounded-lg border border-accent2/35 bg-accent2/10 p-4"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold">{item.description}</p>
                  <p className="mt-1 text-xs text-muted">
                    {item.date} · {item.category} · {item.anomaly_type}
                  </p>
                </div>
                <AlertTriangle className="shrink-0 text-accent2" size={20} aria-hidden="true" />
              </div>
              <p className="mt-3 text-xl font-semibold">{formatRp(item.expense_amount || Math.abs(item.amount))}</p>
              <p className="mt-2 text-sm leading-6 text-text/85">{item.explanation}</p>
              <span className="mt-3 inline-flex rounded-md border border-accent2/40 px-2 py-1 text-xs uppercase tracking-normal text-accent2">
                {item.severity}
              </span>
            </article>
          ))}
        </div>
      )}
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
