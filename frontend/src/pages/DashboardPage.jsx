import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AlertTriangle,
  CheckCircle2,
  FileSearch,
  Info,
  Loader2,
  ShieldAlert,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { api } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { StatCard } from "../components/StatCard";
import { ResultCard } from "../components/ResultCard";
import { DemoModeBanner } from "../components/StatusBadge";

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/api/dashboard/stats")
      .then((res) => setStats(res.data))
      .catch(() => setError("Unable to load dashboard statistics from backend."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="min-h-[50vh] flex items-center justify-center">
        <Loader2 className="w-6 h-6 animate-spin text-iris-500" />
      </div>
    );
  }

  const verdictData = (stats?.verdict_breakdown || []).filter((d) => d.count > 0);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-silver-500 dark:text-silver-400">
            Overview Workspace
          </p>
          <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50">
            Welcome, {user?.full_name?.split(" ")[0] || "Verifier"}
          </h1>
        </div>
        <button
          onClick={() => navigate("/analyze")}
          className="btn-platinum px-5 py-2.5 rounded-xl text-sm font-semibold inline-flex items-center gap-2"
        >
          <UploadCloud className="w-4 h-4" />
          Upload & Verify
        </button>
      </div>

      <DemoModeBanner />

      {error && (
        <div className="px-4 py-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/60 text-xs text-rose-700 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* KPI Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Total Files Analysed"
          value={stats?.total_analysed || 0}
          subtitle={`Avg confidence ${stats?.average_confidence || 0}%`}
          icon={FileSearch}
          accent="silver"
          delay={0}
        />
        <StatCard
          title="Consistent (Green)"
          value={stats?.genuine_count || 0}
          subtitle="No obvious manipulation"
          icon={CheckCircle2}
          accent="emerald"
          delay={0.05}
        />
        <StatCard
          title="Potentially Manipulated"
          value={(stats?.manipulated_count || 0) + (stats?.suspicious_count || 0)}
          subtitle={`${stats?.manipulated_count || 0} red • ${stats?.suspicious_count || 0} yellow`}
          icon={ShieldAlert}
          accent="rose"
          delay={0.1}
        />
        <StatCard
          title="AI Signal Flagged"
          value={stats?.ai_flagged_count || 0}
          subtitle="High synthetic phrasing/artefact score"
          icon={Sparkles}
          accent="iris"
          delay={0.15}
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 glass-panel rounded-2xl p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">
                Verification Activity (Last 7 Days)
              </h2>
              <p className="text-xs text-silver-500 dark:text-silver-400">
                Total analysed documents vs flagged items
              </p>
            </div>
          </div>
          <div className="h-[240px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={stats?.daily_trend || []}>
                <defs>
                  <linearGradient id="pfTotal" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#745DBB" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#745DBB" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="pfFlag" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#F59E0B" stopOpacity={0.32} />
                    <stop offset="95%" stopColor="#F59E0B" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,155,175,0.22)" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#737A8D" }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#737A8D" }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    borderRadius: 12,
                    border: "1px solid rgba(148,155,175,0.3)",
                    fontSize: 12,
                  }}
                />
                <Area type="monotone" dataKey="total" name="Total" stroke="#745DBB" strokeWidth={2} fill="url(#pfTotal)" />
                <Area type="monotone" dataKey="flagged" name="Flagged/Suspicious" stroke="#D97706" strokeWidth={2} fill="url(#pfFlag)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-4 glass-panel rounded-2xl p-5 flex flex-col">
          <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50">
            Result Distribution
          </h2>
          <p className="text-xs text-silver-500 dark:text-silver-400">
            Classification breakdown
          </p>
          <div className="flex-1 min-h-[200px] flex items-center justify-center">
            {verdictData.length > 0 ? (
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie
                    data={verdictData}
                    dataKey="count"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={78}
                    paddingAngle={4}
                  >
                    {verdictData.map((entry, idx) => (
                      <Cell key={idx} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={{ borderRadius: 12, fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="text-center px-4">
                <p className="text-xs text-silver-500 dark:text-silver-400">
                  No analyses yet. Upload a document to populate live statistics.
                </p>
              </div>
            )}
          </div>
          <div className="grid grid-cols-2 gap-2 pt-2">
            {(stats?.verdict_breakdown || []).map((v) => (
              <div key={v.name} className="flex items-center justify-between text-xs px-2.5 py-1.5 rounded-lg bg-silver-100/70 dark:bg-silver-800/50">
                <span className="inline-flex items-center gap-1.5 text-silver-600 dark:text-silver-300">
                  <span className="w-2 h-2 rounded-full" style={{ backgroundColor: v.color }} />
                  {v.name}
                </span>
                <span className="font-mono font-semibold text-silver-900 dark:text-silver-100">{v.count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Verifications */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-silver-900 dark:text-silver-50">
            Recent Verification History
          </h2>
          {stats?.total_analysed > 0 && (
            <button
              onClick={() => navigate("/history")}
              className="text-xs font-semibold text-iris-600 dark:text-silver-300 hover:underline"
            >
              View all ({stats.total_analysed})
            </button>
          )}
        </div>

        {stats?.recent_records?.length ? (
          <div className="grid grid-cols-1 gap-4">
            {stats.recent_records.map((rec, i) => (
              <ResultCard key={rec.id} record={rec} index={i} />
            ))}
          </div>
        ) : (
          <div className="glass-panel rounded-2xl p-10 text-center">
            <UploadCloud className="w-10 h-10 mx-auto text-silver-400" />
            <h3 className="mt-3 text-sm font-semibold text-silver-900 dark:text-silver-100">
              No files verified yet
            </h3>
            <p className="mt-1 text-xs text-silver-500 dark:text-silver-400 max-w-md mx-auto">
              Upload a PDF, DOCX, image, marks card, or identity proof to receive a real forensic authenticity analysis and downloadable PDF report.
            </p>
            <button
              onClick={() => navigate("/analyze")}
              className="mt-5 btn-platinum px-5 py-2.5 rounded-xl text-xs font-semibold"
            >
              Analyze Your First File
            </button>
          </div>
        )}
      </div>

      {/* Accuracy & Limitations Box */}
      <div className="glass-panel rounded-2xl p-5 flex items-start gap-3.5">
        <div className="w-9 h-9 rounded-xl bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/50 flex items-center justify-center shrink-0">
          <AlertTriangle className="w-4.5 h-4.5 text-amber-600 dark:text-amber-400" />
        </div>
        <div className="space-y-1">
          <h3 className="text-sm font-bold text-silver-900 dark:text-silver-100 flex items-center gap-1.5">
            Verification Accuracy & Limitations
          </h3>
          <p className="text-xs text-silver-600 dark:text-silver-400 leading-relaxed">
            No AI-detection or forensic algorithm can guarantee 100% certainty. Messaging apps and PDF compressors
            routinely strip metadata and alter compression levels, which may look similar to editing traces.
            Always treat PROOFLY results as supporting evidence — official authenticity of IDs or university
            marks cards requires confirmation from the issuing authority.
          </p>
          <p className="text-[11px] text-silver-500 inline-flex items-center gap-1 pt-1">
            <Info className="w-3.5 h-3.5" /> Check Settings → Engine Capabilities to inspect which modules and OCR binaries are active locally.
          </p>
        </div>
      </div>
    </div>
  );
}
