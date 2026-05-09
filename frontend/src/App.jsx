import { useMemo, useState } from "react";
import { AlertCircle, BarChart3, BrainCircuit, Landmark } from "lucide-react";
import UploadZone from "./components/UploadZone.jsx";
import Dashboard from "./components/Dashboard.jsx";
import ChatBot from "./components/ChatBot.jsx";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export default function App() {
  const [summary, setSummary] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [charts, setCharts] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [budget, setBudget] = useState(null);
  const [selectedMonth, setSelectedMonth] = useState("all");
  const [loading, setLoading] = useState(false);
  const [chartLoading, setChartLoading] = useState(false);
  const [error, setError] = useState("");

  const monthOptions = useMemo(() => summary?.months || [], [summary]);
  const hasData = Boolean(summary);

  async function handleUpload(file) {
    setLoading(true);
    setError("");
    setCharts(null);
    setAnomalies([]);
    setBudget(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      await requestJson("/api/upload", {
        method: "POST",
        body: formData
      });

      const categorized = await requestJson("/api/categorize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ use_llm: false })
      });

      setSummary(categorized.summary);
      setTransactions(categorized.transactions);
      setSelectedMonth("all");
      await refreshInsights("all");
    } catch (uploadError) {
      setError(uploadError.message);
    } finally {
      setLoading(false);
    }
  }

  async function refreshInsights(month) {
    const [chartResponse, anomalyResponse, budgetResponse] = await Promise.all([
      requestJson(`/api/charts/monthly?month=${encodeURIComponent(month || "all")}`),
      requestJson("/api/anomalies"),
      requestJson("/api/budget-recommend", { method: "POST" })
    ]);
    setCharts(chartResponse.charts);
    setAnomalies(anomalyResponse.anomalies);
    setBudget(budgetResponse.plan);
  }

  async function handleMonthChange(month) {
    setSelectedMonth(month);
    setChartLoading(true);
    setError("");
    try {
      const chartResponse = await requestJson(`/api/charts/monthly?month=${encodeURIComponent(month)}`);
      setCharts(chartResponse.charts);
    } catch (chartError) {
      setError(chartError.message);
    } finally {
      setChartLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-bg pb-36 text-text">
      <header className="sticky top-0 z-30 border-b border-white/10 bg-bg/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded-lg bg-accent text-white">
              <Landmark size={22} aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-lg font-semibold tracking-normal sm:text-xl">
                Personal AI Finance Analyzer
              </h1>
              <p className="truncate text-xs text-muted">
                Data diproses di browser/server lokal, tidak disimpan permanen
              </p>
            </div>
          </div>
          <div className="hidden items-center gap-2 text-sm text-muted md:flex">
            <BrainCircuit size={18} className="text-accent3" aria-hidden="true" />
            Groq-ready Q&amp;A
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-5 sm:px-6">
        <UploadZone onUpload={handleUpload} loading={loading} sampleUrl={`${API_BASE}/api/sample`} />

        {error ? (
          <div className="mt-4 flex items-start gap-3 rounded-lg border border-accent2/40 bg-accent2/10 p-4 text-sm text-text">
            <AlertCircle className="mt-0.5 shrink-0 text-accent2" size={18} aria-hidden="true" />
            <p>{error}</p>
          </div>
        ) : null}

        {hasData ? (
          <Dashboard
            summary={summary}
            transactions={transactions}
            charts={charts}
            anomalies={anomalies}
            budget={budget}
            monthOptions={monthOptions}
            selectedMonth={selectedMonth}
            onMonthChange={handleMonthChange}
            chartLoading={chartLoading}
          />
        ) : (
          <section className="mt-6 grid gap-4 md:grid-cols-3">
            {[
              ["Upload CSV", "Kolom fleksibel untuk date, amount/debit-credit, dan description."],
              ["Auto Analysis", "Kategori, chart, heatmap, dan anomaly detection berjalan setelah upload."],
              ["Ask Anything", "Chat memakai ringkasan transaksi agar token tetap hemat."]
            ].map(([title, copy]) => (
              <div key={title} className="rounded-lg border border-white/10 bg-surface p-5">
                <BarChart3 className="mb-4 text-accent" size={24} aria-hidden="true" />
                <h2 className="text-base font-semibold">{title}</h2>
                <p className="mt-2 text-sm leading-6 text-muted">{copy}</p>
              </div>
            ))}
          </section>
        )}
      </main>

      <ChatBot apiBase={API_BASE} disabled={!hasData} />
    </div>
  );
}

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = payload.detail || payload.message || "Request gagal diproses.";
    throw new Error(Array.isArray(detail) ? detail.map((item) => item.msg).join(", ") : detail);
  }
  return payload;
}
