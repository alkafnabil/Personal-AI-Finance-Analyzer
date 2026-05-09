import { useState } from "react";
import { Loader2, MessageCircle, Send } from "lucide-react";

const EXAMPLES = [
  "Berapa total pengeluaran bulan lalu?",
  "Kategori apa yang paling boros?",
  "Kapan saya paling banyak belanja?",
  "Gimana cara hemat di transportasi?"
];

export default function ChatBot({ apiBase, disabled }) {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function sendMessage(text = message) {
    const trimmed = text.trim();
    if (!trimmed || disabled || loading) return;

    const nextHistory = [...history, { role: "user", content: trimmed }];
    setHistory(nextHistory);
    setMessage("");
    setLoading(true);
    setError("");
    setOpen(true);

    try {
      const response = await fetch(`${apiBase}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: trimmed,
          history: history.slice(-6)
        })
      });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(payload.detail || "Chat request gagal.");
      setHistory([...nextHistory, { role: "assistant", content: payload.answer }]);
    } catch (chatError) {
      setError(chatError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-x-0 bottom-0 z-40 border-t border-white/10 bg-bg/95 px-4 py-3 backdrop-blur">
      <div className="mx-auto max-w-7xl">
        {open ? (
          <div className="mb-3 max-h-72 overflow-y-auto rounded-lg border border-white/10 bg-surface p-3 scrollbar-thin">
            {history.length === 0 ? (
              <p className="text-sm text-muted">Ask anything about your uploaded transactions.</p>
            ) : (
              <div className="space-y-3">
                {history.map((item, index) => (
                  <div
                    key={`${item.role}-${index}`}
                    className={`max-w-3xl rounded-lg px-3 py-2 text-sm leading-6 ${
                      item.role === "user" ? "ml-auto bg-accent text-white" : "bg-bg text-text"
                    }`}
                  >
                    {item.content}
                  </div>
                ))}
                {loading ? (
                  <div className="inline-flex items-center gap-2 rounded-lg bg-bg px-3 py-2 text-sm text-muted">
                    <Loader2 size={16} className="animate-spin" aria-hidden="true" />
                    Typing
                  </div>
                ) : null}
              </div>
            )}
            {error ? <p className="mt-2 text-sm text-accent2">{error}</p> : null}
          </div>
        ) : null}

        <div className="mb-2 flex gap-2 overflow-x-auto pb-1">
          {EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              disabled={disabled || loading}
              onClick={() => sendMessage(example)}
              className="shrink-0 rounded-md border border-white/10 px-3 py-1.5 text-xs text-muted transition hover:border-accent hover:text-text disabled:cursor-not-allowed disabled:opacity-50"
            >
              {example}
            </button>
          ))}
        </div>

        <form
          className="flex items-center gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            sendMessage();
          }}
        >
          <button
            type="button"
            onClick={() => setOpen((value) => !value)}
            className="grid h-11 w-11 shrink-0 place-items-center rounded-md border border-white/10 text-accent transition hover:border-accent"
            aria-label="Toggle chat"
          >
            <MessageCircle size={20} aria-hidden="true" />
          </button>
          <input
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            disabled={disabled}
            placeholder={disabled ? "Upload CSV dulu untuk mulai chat" : "Ask anything..."}
            className="h-11 min-w-0 flex-1 rounded-md border border-white/10 bg-surface px-4 text-sm text-text outline-none placeholder:text-muted focus:border-accent disabled:cursor-not-allowed disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={disabled || loading || !message.trim()}
            className="inline-flex h-11 items-center gap-2 rounded-md bg-accent px-4 text-sm font-semibold text-white transition hover:bg-accent/90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? <Loader2 size={18} className="animate-spin" aria-hidden="true" /> : <Send size={18} aria-hidden="true" />}
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
