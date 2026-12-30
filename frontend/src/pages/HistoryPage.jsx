import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Download, Eye, Loader2, Search, Trash2 } from "lucide-react";
import { api, downloadAuthorizedPdf, formatBytes, formatDateTime } from "../services/api";
import { StatusBadge } from "../components/StatusBadge";

export function HistoryPage() {
  const navigate = useNavigate();
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [verdict, setVerdict] = useState("all");
  const [busyId, setBusyId] = useState("");

  const loadRecords = useCallback(() => {
    setLoading(true);
    api
      .get("/api/history", { params: { search: search || undefined, category, verdict } })
      .then((res) => setRecords(res.data || []))
      .finally(() => setLoading(false));
  }, [search, category, verdict]);

  useEffect(() => {
    const t = setTimeout(loadRecords, 220);
    return () => clearTimeout(t);
  }, [loadRecords]);

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Permanently delete "${name}" and its uploaded file?`)) return;
    setBusyId(id);
    try {
      await api.delete(`/api/history/${id}?delete_metadata=true`);
      setRecords((prev) => prev.filter((r) => r.id !== id));
    } finally {
      setBusyId("");
    }
  };

  const handleDownload = async (rec) => {
    setBusyId(rec.id);
    try {
      await downloadAuthorizedPdf(rec.id, rec.original_filename);
    } finally {
      setBusyId("");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-silver-500 dark:text-silver-400">
          Audit Trail
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50">
          History & Previous Reports
        </h1>
      </div>

      {/* Filters */}
      <div className="glass-panel rounded-2xl p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-silver-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by file name..."
            className="w-full pl-10 pr-3 py-2 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-xs focus:outline-none focus:ring-2 focus:ring-iris-400/40"
          />
        </div>

        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-xs font-medium"
        >
          <option value="all">All Categories</option>
          <option value="document">Documents</option>
          <option value="image">Images</option>
          <option value="identity">Identity Proofs</option>
          <option value="academic">Marks Cards</option>
          <option value="certificate">Certificates</option>
        </select>

        <select
          value={verdict}
          onChange={(e) => setVerdict(e.target.value)}
          className="px-3 py-2 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-xs font-medium"
        >
          <option value="all">All Verdicts</option>
          <option value="GREEN">Green (Consistent)</option>
          <option value="YELLOW">Yellow (Suspicious)</option>
          <option value="RED">Red (Strong Indicators)</option>
          <option value="GREY">Grey (Unable)</option>
        </select>
      </div>

      {/* Table */}
      <div className="glass-panel rounded-2xl overflow-hidden">
        {loading ? (
          <div className="p-12 flex justify-center">
            <Loader2 className="w-6 h-6 animate-spin text-iris-500" />
          </div>
        ) : records.length === 0 ? (
          <div className="p-12 text-center text-xs text-silver-500">
            No verification records match your current filters.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-silver-100/90 dark:bg-silver-800/80 text-silver-600 dark:text-silver-300 border-b border-silver-200 dark:border-silver-700">
                <tr>
                  <th className="px-4 py-3 font-semibold">File</th>
                  <th className="px-4 py-3 font-semibold">Category</th>
                  <th className="px-4 py-3 font-semibold">Verdict</th>
                  <th className="px-4 py-3 font-semibold text-right">Confidence</th>
                  <th className="px-4 py-3 font-semibold">Analysed</th>
                  <th className="px-4 py-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-silver-200/70 dark:divide-silver-800">
                {records.map((rec) => (
                  <tr
                    key={rec.id}
                    className="hover:bg-iris-50/40 dark:hover:bg-silver-800/40 transition-colors"
                  >
                    <td className="px-4 py-3">
                      <p className="font-semibold text-silver-900 dark:text-silver-100 truncate max-w-[240px]">
                        {rec.original_filename}
                      </p>
                      <p className="text-[11px] font-mono text-silver-500">
                        {formatBytes(rec.file_size_bytes)} • {rec.file_extension.toUpperCase()}
                      </p>
                    </td>
                    <td className="px-4 py-3 capitalize text-silver-600 dark:text-silver-300">
                      {rec.file_category}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge color={rec.verdict_color} />
                    </td>
                    <td className="px-4 py-3 font-mono font-bold text-right text-silver-900 dark:text-silver-100">
                      {rec.confidence_score}%
                    </td>
                    <td className="px-4 py-3 text-silver-500 dark:text-silver-400 whitespace-nowrap">
                      {formatDateTime(rec.created_at)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          title="View detailed report"
                          onClick={() => navigate(`/reports/${rec.id}`)}
                          className="p-2 rounded-lg btn-silver"
                        >
                          <Eye className="w-3.5 h-3.5" />
                        </button>
                        <button
                          title="Download PDF report"
                          disabled={busyId === rec.id}
                          onClick={() => handleDownload(rec)}
                          className="p-2 rounded-lg btn-silver disabled:opacity-50"
                        >
                          <Download className="w-3.5 h-3.5" />
                        </button>
                        <button
                          title="Delete file & record"
                          disabled={busyId === rec.id}
                          onClick={() => handleDelete(rec.id, rec.original_filename)}
                          className="p-2 rounded-lg text-silver-500 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/50 border border-transparent hover:border-rose-200 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
