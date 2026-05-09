import { useState } from "react";
import Plot from "react-plotly.js";
import { BarChart3, Grid3X3, LineChart, Loader2, PieChart } from "lucide-react";

const TABS = [
  { key: "monthly_spending", label: "Monthly", icon: BarChart3 },
  { key: "category_donut", label: "Category", icon: PieChart },
  { key: "daily_spending", label: "Daily", icon: LineChart },
  { key: "category_heatmap", label: "Heatmap", icon: Grid3X3 }
];

export default function Charts({ charts, loading }) {
  const [active, setActive] = useState("monthly_spending");
  const chart = charts?.[active];

  return (
    <div className="rounded-lg border border-white/10 bg-surface p-4">
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h2 className="text-base font-semibold">Charts</h2>
        <div className="grid grid-cols-2 gap-2 sm:flex">
          {TABS.map(({ key, label, icon: Icon }) => (
            <button
              key={key}
              type="button"
              onClick={() => setActive(key)}
              className={`inline-flex h-9 items-center justify-center gap-2 rounded-md px-3 text-sm transition ${
                active === key ? "bg-accent text-white" : "border border-white/10 text-muted hover:text-text"
              }`}
            >
              <Icon size={16} aria-hidden="true" />
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="min-h-[380px] overflow-hidden rounded-lg border border-white/5 bg-[#111118]">
        {loading || !chart ? (
          <div className="grid h-[380px] place-items-center text-muted">
            <div className="flex items-center gap-2">
              <Loader2 size={18} className="animate-spin" aria-hidden="true" />
              Loading chart
            </div>
          </div>
        ) : (
          <Plot
            data={chart.data}
            layout={{
              ...chart.layout,
              autosize: true,
              height: 380
            }}
            config={{ responsive: true, displaylogo: false }}
            useResizeHandler
            className="h-[380px] w-full"
          />
        )}
      </div>
    </div>
  );
}
