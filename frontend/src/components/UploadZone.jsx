import { useRef, useState } from "react";
import { Download, Loader2, UploadCloud } from "lucide-react";

export default function UploadZone({ onUpload, loading, sampleUrl }) {
  const inputRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  function handleFiles(files) {
    const file = files?.[0];
    if (file) onUpload(file);
  }

  return (
    <section
      className={`rounded-lg border border-dashed p-5 transition ${
        dragging ? "border-accent bg-accent/10" : "border-white/15 bg-surface"
      }`}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        handleFiles(event.dataTransfer.files);
      }}
    >
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-4">
          <div className="grid h-12 w-12 shrink-0 place-items-center rounded-lg bg-accent/15 text-accent">
            <UploadCloud size={26} aria-hidden="true" />
          </div>
          <div>
            <h2 className="text-base font-semibold">Upload CSV transaksi bank kamu</h2>
            <p className="mt-1 text-sm text-muted">
              Maksimal 10MB. Mendukung kolom date/tanggal, amount/debit-credit, description/keterangan.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <input
            ref={inputRef}
            type="file"
            accept=".csv,text/csv"
            className="hidden"
            onChange={(event) => handleFiles(event.target.files)}
          />
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            disabled={loading}
            className="inline-flex h-10 items-center gap-2 rounded-md bg-accent px-4 text-sm font-semibold text-white transition hover:bg-accent/90 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? <Loader2 size={18} className="animate-spin" aria-hidden="true" /> : <UploadCloud size={18} aria-hidden="true" />}
            {loading ? "Memproses" : "Pilih CSV"}
          </button>
          <a
            href={sampleUrl}
            className="inline-flex h-10 items-center gap-2 rounded-md border border-white/10 px-4 text-sm font-semibold text-text transition hover:border-accent/60"
          >
            <Download size={18} aria-hidden="true" />
            Sample
          </a>
        </div>
      </div>
    </section>
  );
}
