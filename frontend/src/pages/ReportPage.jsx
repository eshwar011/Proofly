import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  FileText,
  Info,
  Loader2,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import { api, downloadAuthorizedPdf, fetchAuthorizedBlobUrl, formatBytes, formatDateTime } from "../services/api";
import { DemoModeBanner, getVerdictStyle, StatusBadge } from "../components/StatusBadge";

export function ReportPage() {
  const { recordId } = useParams();
  const navigate = useNavigate();
  const [record, setRecord] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [previewUrl, setPreviewUrl] = useState("");
  const [elaUrl, setElaUrl] = useState("");
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    let active = true;
    const urls = [];
    setLoading(true);
    api
      .get(`/api/history/${recordId}`)
      .then(async (res) => {
        if (!active) return;
        const rec = res.data;
        setRecord(rec);
        if (!rec.file_deleted) {
          const pUrl = await fetchAuthorizedBlobUrl(`/api/history/${recordId}/file`).catch(() => "");
          if (active && pUrl) {
            urls.push(pUrl);
            setPreviewUrl(pUrl);
          }
        }
        if (rec.artifact_filename) {
          const eUrl = await fetchAuthorizedBlobUrl(`/api/history/${recordId}/artifact/ela`).catch(() => "");
          if (active && eUrl) {
            urls.push(eUrl);
            setElaUrl(eUrl);
          }
        }
      })
      .catch(() => setError("Report not found or you do not have access."))
      .finally(() => active && setLoading(false));

    return () => {
      active = false;
      urls.forEach((u) => URL.revokeObjectURL(u));
    };
  }, [recordId]);

  const handleDownloadPdf = async () => {
    if (!record) return;
    setDownloading(true);
    try {
      await downloadAuthorizedPdf(record.id, record.original_filename);
    } finally {
      setDownloading(false);
    }
  };

  const handleDelete = async () => {
    if (!record) return;
    if (!window.confirm("Delete this report and its stored file permanently?")) return;
    await api.delete(`/api/history/${record.id}?delete_metadata=true`);
    navigate("/history");
  };

  if (loading) {
    return (
      <div className="min-h-[50vh] flex items-center justify-center">
        <Loader2 className="w-6 h-6 animate-spin text-iris-500" />
      </div>
    );
  }

  if (error || !record) {
    return (
      <div className="glass-panel rounded-2xl p-10 text-center space-y-3">
        <p className="text-sm font-semibold text-rose-600">{error || "Report unavailable"}</p>
        <button onClick={() => navigate("/history")} className="btn-silver px-4 py-2 rounded-xl text-xs font-semibold">
          Back to History
        </button>
      </div>
    );
  }

  const s = getVerdictStyle(record.verdict_color);
  const isImage = record.mime_type?.startsWith("image/");
  const isPdf = record.mime_type === "application/pdf";
  const metaFields = record.metadata_report?.fields || {};

  const sevIcon = (sev) => {
    if (sev === "high") return <ShieldAlert className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />;
    if (sev === "medium" || sev === "low") return <AlertTriangle className="w-4 h-4 text-amber-500 shrink-0 mt-0.5" />;
    if (sev === "pass") return <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />;
    return <Info className="w-4 h-4 text-silver-400 shrink-0 mt-0.5" />;
  };

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-silver-600 dark:text-silver-300 hover:text-silver-900"
        >
          <ArrowLeft className="w-4 h-4" /> Back
        </button>
        <div className="flex items-center gap-2.5">
          <button
            onClick={handleDelete}
            className="btn-silver px-3.5 py-2 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5 text-rose-600 dark:text-rose-400"
          >
            <Trash2 className="w-3.5 h-3.5" /> Delete
          </button>
          <button
            id="download-pdf-btn"
            disabled={downloading}
            onClick={handleDownloadPdf}
            className="btn-platinum px-4 py-2 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5 disabled:opacity-60"
          >
            {downloading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
            Download PDF Report
          </button>
        </div>
      </div>

      {/* Verdict Summary Header */}
      <div className="glass-panel rounded-3xl p-6 sm:p-7 space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5 min-w-0">
            <StatusBadge color={record.verdict_color} label={record.verdict_label} />
            <h1 className="text-xl sm:text-2xl font-bold text-silver-900 dark:text-silver-50 break-all">
              {record.original_filename}
            </h1>
            <p className="text-sm text-silver-600 dark:text-silver-300">{record.assessment}</p>
          </div>
          <div className="rounded-2xl bg-silver-100/80 dark:bg-silver-800/60 border border-silver-200 dark:border-silver-700 px-5 py-3 text-center shrink-0">
            <p className="text-[10px] uppercase tracking-wider font-semibold text-silver-500">Confidence</p>
            <p className="text-3xl font-extrabold font-mono text-silver-900 dark:text-silver-50">
              {record.confidence_score}%
            </p>
          </div>
        </div>

        <p className="text-xs text-silver-600 dark:text-silver-400 leading-relaxed">{record.explanation}</p>

        <div className="h-2 rounded-full bg-silver-200 dark:bg-silver-800 overflow-hidden">
          <div className={`h-full rounded-full ${s.bar}`} style={{ width: `${record.confidence_score}%` }} />
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs pt-1">
          <div>
            <span className="text-silver-500 block text-[10px] uppercase">Category</span>
            <span className="font-semibold capitalize">{record.file_category}</span>
          </div>
          <div>
            <span className="text-silver-500 block text-[10px] uppercase">Size / Format</span>
            <span className="font-mono font-semibold">
              {formatBytes(record.file_size_bytes)} • {record.file_extension.toUpperCase()}
            </span>
          </div>
          <div>
            <span className="text-silver-500 block text-[10px] uppercase">AI Signal</span>
            <span className="font-mono font-semibold">
              {record.ai_likelihood_score !== null && record.ai_likelihood_score !== undefined
                ? `${Math.round(record.ai_likelihood_score)}%`
                : "Not applicable"}
            </span>
          </div>
          <div>
            <span className="text-silver-500 block text-[10px] uppercase">Analysed On</span>
            <span className="font-semibold">{formatDateTime(record.created_at)}</span>
          </div>
        </div>

        <div className="text-[11px] font-mono text-silver-500 dark:text-silver-400 break-all pt-2 border-t border-silver-200/70 dark:border-silver-800">
          SHA-256: {record.sha256_hash}
        </div>
      </div>

      {record.is_demo_mode && <DemoModeBanner />}

      {/* File Preview + ELA */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="glass-panel rounded-2xl p-5 space-y-3">
          <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">Uploaded File Preview</h2>
          <div className="relative rounded-xl border border-silver-200 dark:border-silver-700 bg-silver-100/70 dark:bg-silver-900/70 overflow-hidden min-h-[260px] flex items-center justify-center">
            {record.file_deleted ? (
              <p className="text-xs text-silver-500 p-6 text-center">Original file deleted per retention policy.</p>
            ) : isImage && previewUrl ? (
              <>
                <img src={previewUrl} alt={record.original_filename} className="max-h-[380px] w-full object-contain" />
                {(record.suspicious_regions || []).map((reg, i) => (
                  <div
                    key={i}
                    title={reg.label}
                    className="absolute border-2 border-rose-500 bg-rose-500/15 rounded"
                    style={{
                      left: `${reg.x}%`,
                      top: `${reg.y}%`,
                      width: `${reg.width}%`,
                      height: `${reg.height}%`,
                    }}
                  />
                ))}
              </>
            ) : isPdf && previewUrl ? (
              <iframe title="PDF Preview" src={previewUrl} className="w-full h-[380px]" />
            ) : (
              <div className="p-6 text-center space-y-2">
                <FileText className="w-10 h-10 mx-auto text-silver-400" />
                <p className="text-xs text-silver-500">Inline preview unavailable for this file format.</p>
              </div>
            )}
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-5 space-y-3">
          <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">
            {elaUrl ? "Suspicious Areas / ELA Heatmap" : "Module Score Breakdown"}
          </h2>
          {elaUrl ? (
            <div className="space-y-3">
              <div className="rounded-xl overflow-hidden bg-silver-950 border border-silver-200 dark:border-silver-700 flex items-center justify-center min-h-[260px]">
                <img src={elaUrl} alt="ELA Forensic Heatmap" className="max-h-[320px] w-full object-contain" />
              </div>
              <p className="text-[11px] text-silver-500">
                Brighter areas indicate higher JPEG recompression residuals.{" "}
                {(record.suspicious_regions || []).length} localized outlier zone(s) highlighted on the original preview.
              </p>
            </div>
          ) : (
            <div className="space-y-3 pt-1">
              {(record.breakdown || []).map((b, i) => (
                <div key={i} className="p-3 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
                  <div className="flex items-center justify-between text-xs font-semibold">
                    <span>{b.module}</span>
                    <span className="font-mono">{Math.round(b.score)}/100</span>
                  </div>
                  <div className="mt-1.5 h-1.5 rounded-full bg-silver-200 dark:bg-silver-700 overflow-hidden">
                    <div
                      className={`h-full rounded-full ${
                        b.status === "flag" ? "bg-rose-500" : b.status === "warn" ? "bg-amber-500" : b.status === "pass" ? "bg-emerald-500" : "bg-silver-400"
                      }`}
                      style={{ width: `${b.score}%` }}
                    />
                  </div>
                  <p className="mt-1.5 text-[11px] text-silver-500 dark:text-silver-400">{b.summary}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Indicators & Evidence */}
      <div className="glass-panel rounded-2xl p-6 space-y-4">
        <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">
          Detection Evidence & Indicators ({(record.indicators || []).length})
        </h2>
        <div className="space-y-2.5">
          {(record.indicators || []).map((ind, idx) => (
            <div
              key={idx}
              className="flex items-start gap-3 p-3.5 rounded-xl bg-silver-100/60 dark:bg-silver-800/40 border border-silver-200/70 dark:border-silver-700/60"
            >
              {sevIcon(ind.severity)}
              <div className="min-w-0">
                <p className="text-xs font-bold text-silver-900 dark:text-silver-100">{ind.title}</p>
                <p className="mt-0.5 text-xs text-silver-600 dark:text-silver-400 leading-relaxed">{ind.detail}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Metadata & Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="glass-panel rounded-2xl p-6 space-y-3">
          <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">Metadata Analysis</h2>
          <div className="divide-y divide-silver-200/70 dark:divide-silver-800 text-xs max-h-[340px] overflow-y-auto">
            {Object.entries(metaFields).map(([k, v]) => (
              <div key={k} className="py-2 flex items-start justify-between gap-4">
                <span className="font-mono text-silver-500 shrink-0">{k}</span>
                <span className="font-medium text-right text-silver-900 dark:text-silver-100 break-all">
                  {typeof v === "object" ? JSON.stringify(v) : String(v)}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-6 space-y-5">
          <div className="space-y-2.5">
            <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">Recommendations</h2>
            <ul className="space-y-2 text-xs text-silver-600 dark:text-silver-300">
              {(record.recommendations || []).map((r, i) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="w-3.5 h-3.5 text-iris-600 dark:text-silver-300 shrink-0 mt-0.5" />
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="pt-3 border-t border-silver-200/70 dark:border-silver-800 space-y-1.5">
            <h3 className="text-xs font-bold text-silver-800 dark:text-silver-200">Limitations Disclaimer</h3>
            {(record.limitations || []).map((lim, i) => (
              <p key={i} className="text-[11px] text-silver-500 dark:text-silver-400">
                • {lim}
              </p>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
