import React, { useState } from "react";
import { AnimatePresence } from "framer-motion";
import { FileCheck2, ShieldAlert, Sparkles } from "lucide-react";
import { api } from "../services/api";
import { FileUploader } from "../components/FileUploader";
import { ScanningOverlay } from "../components/ScanningOverlay";
import { ResultCard } from "../components/ResultCard";
import { DemoModeBanner } from "../components/StatusBadge";

const CATEGORIES = [
  { id: "document", label: "General Document", desc: "PDF / Word contracts, letters, reports" },
  { id: "image", label: "Image / Photo", desc: "JPG / PNG authenticity & ELA scan" },
  { id: "academic", label: "Marks Card", desc: "Subject marks sum & font check" },
  { id: "certificate", label: "Certificate", desc: "Academic / experience certificates" },
];

export function AnalyzePage() {
  const [files, setFiles] = useState([]);
  const [category, setCategory] = useState("document");
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [results, setResults] = useState([]);

  const handleAnalyze = async () => {
    if (!files.length) return;
    setError("");
    setUploading(true);
    setProgress(0);
    setResults([]);

    const formData = new FormData();
    files.forEach((item) => formData.append("files", item.file));
    formData.append("category", category);

    try {
      const res = await api.post("/api/analyze/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (evt) => {
          if (evt.total) setProgress(Math.round((evt.loaded * 100) / evt.total));
        },
      });
      setResults(res.data || []);
    } catch (err) {
      setError(err.response?.data?.detail || "Analysis failed. Please verify the backend is running.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-silver-500 dark:text-silver-400">
          Multi-Format Forensics
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50">
          Analyze Documents & Images
        </h1>
        <p className="mt-1.5 text-sm text-silver-600 dark:text-silver-400 max-w-2xl">
          Upload one or multiple files to inspect metadata, font consistency, compression residuals (ELA),
          noise variance, and AI-generation indicators.
        </p>
      </div>

      <DemoModeBanner />

      <div className="glass-panel rounded-2xl p-6 space-y-6">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-silver-500 mb-3">
            1. Select Document Category
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {CATEGORIES.map((c) => {
              const active = category === c.id;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setCategory(c.id)}
                  className={`text-left p-3.5 rounded-xl border transition-all ${
                    active
                      ? "bg-silver-900 text-white border-silver-900 dark:bg-silver-100 dark:text-silver-950 dark:border-silver-100 shadow-sm"
                      : "bg-white/60 dark:bg-silver-800/40 text-silver-700 dark:text-silver-300 border-silver-200 dark:border-silver-700 hover:border-iris-300"
                  }`}
                >
                  <p className="text-xs font-bold">{c.label}</p>
                  <p className={`mt-1 text-[11px] ${active ? "text-silver-300 dark:text-silver-600" : "text-silver-500"}`}>
                    {c.desc}
                  </p>
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-silver-500 mb-3">
            2. Upload Files (up to 10 per batch)
          </p>
          <FileUploader
            files={files}
            onFilesChange={setFiles}
            multiple
            uploading={uploading}
            progress={progress}
          />
        </div>

        {error && (
          <div className="flex items-start gap-2 px-4 py-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-xs text-rose-700 dark:text-rose-300">
            <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
          <span className="text-xs text-silver-500 dark:text-silver-400 inline-flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5" />
            {files.length} file(s) staged • SHA-256 integrity hash computed server-side
          </span>
          <div className="flex items-center gap-2.5">
            {files.length > 0 && !uploading && (
              <button type="button" onClick={() => setFiles([])} className="btn-silver px-4 py-2.5 rounded-xl text-xs font-semibold">
                Clear All
              </button>
            )}
            <button
              id="start-analysis-btn"
              type="button"
              disabled={!files.length || uploading}
              onClick={handleAnalyze}
              className="btn-platinum px-6 py-2.5 rounded-xl text-sm font-semibold inline-flex items-center gap-2 disabled:opacity-50"
            >
              <FileCheck2 className="w-4 h-4" />
              {uploading ? "Analysing..." : `Analyze ${files.length || ""} File${files.length === 1 ? "" : "s"}`}
            </button>
          </div>
        </div>
      </div>

      <AnimatePresence>
        {uploading && <ScanningOverlay key="scan" />}
      </AnimatePresence>

      {results.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-base font-bold text-silver-900 dark:text-silver-50">
            Analysis Results ({results.length})
          </h2>
          <div className="grid grid-cols-1 gap-4">
            {results.map((rec, i) => (
              <ResultCard key={rec.id} record={rec} index={i} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
