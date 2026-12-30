import React from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, CalendarClock, FileText, ShieldCheck, Sparkles, AlertCircle } from "lucide-react";
import { formatDateTime } from "../services/api";
import { getVerdictStyle, StatusBadge } from "./StatusBadge";

/**
 * Centerpiece Compact Result Card matching Section 9 specification.
 * Classifications: GREEN | RED | YELLOW | GREY
 */
export function ResultCard({ record, index = 0 }) {
  const navigate = useNavigate();
  const s = getVerdictStyle(record.verdict_color);

  const officialLabel =
    record.official_verification_status === "OFFICIALLY_VERIFIED"
      ? "Officially verified"
      : record.official_verification_status === "DEMO_MODE_LOCAL_ONLY"
      ? "Not officially verified (Demo mode)"
      : "Not officially verified";

  const topIndicators = (record.indicators || [])
    .filter((i) => i.severity !== "pass")
    .slice(0, 2);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: index * 0.06 }}
      className="glass-panel glass-panel-hover rounded-2xl p-5 flex flex-col gap-4"
    >
      {/* Top Row */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-start gap-3 min-w-0">
          <div className="w-10 h-10 rounded-xl bg-silver-100 dark:bg-silver-800 border border-silver-200 dark:border-silver-700 flex items-center justify-center shrink-0">
            <FileText className="w-5 h-5 text-silver-600 dark:text-silver-300" />
          </div>
          <div className="min-w-0">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-silver-400">
              {record.file_category}
              {record.file_subtype ? ` • ${record.file_subtype.replace("_", " ")}` : ""}
            </p>
            <h3
              className="font-semibold text-sm sm:text-base text-silver-900 dark:text-silver-50 truncate max-w-[340px]"
              title={record.original_filename}
            >
              {record.original_filename}
            </h3>
          </div>
        </div>
        <StatusBadge color={record.verdict_color} label={record.verdict_label} />
      </div>

      {/* Assessment & Score Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="sm:col-span-2 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 px-3.5 py-2.5 border border-silver-200/70 dark:border-silver-700/60">
          <p className="text-xs font-semibold text-silver-900 dark:text-silver-100">
            {record.assessment}
          </p>
          <p className="mt-1 text-xs text-silver-600 dark:text-silver-400 leading-relaxed">
            {record.explanation}
          </p>
        </div>
        <div className="rounded-xl bg-silver-100/70 dark:bg-silver-800/50 px-3.5 py-2.5 border border-silver-200/70 dark:border-silver-700/60 flex flex-col justify-center">
          <div className="flex items-baseline justify-between">
            <span className="text-[11px] uppercase tracking-wider font-medium text-silver-500">
              Confidence
            </span>
            <span className="text-xl font-bold font-mono text-silver-900 dark:text-silver-50">
              {record.confidence_score}%
            </span>
          </div>
          <div className="mt-2 h-1.5 w-full rounded-full bg-silver-200 dark:bg-silver-700 overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-700 ${s.bar}`}
              style={{ width: `${record.confidence_score}%` }}
            />
          </div>
          {record.manipulation_risk_score !== null && record.manipulation_risk_score !== undefined && (
            <div className="mt-2 flex items-center justify-between text-[11px] text-silver-500 dark:text-silver-400">
              <span>Risk Index</span>
              <span className="font-mono font-semibold text-silver-700 dark:text-silver-200">
                {Math.round(record.manipulation_risk_score)}/100
              </span>
            </div>
          )}
          {record.ai_likelihood_score !== null && record.ai_likelihood_score !== undefined && (
            <div className="mt-1 flex items-center justify-between text-[11px] text-silver-500 dark:text-silver-400">
              <span className="inline-flex items-center gap-1">
                <Sparkles className="w-3 h-3" /> AI Signal
              </span>
              <span className="font-mono font-semibold text-silver-700 dark:text-silver-200">
                {Math.round(record.ai_likelihood_score)}%
              </span>
            </div>
          )}
        </div>
      </div>

      {/* Indicators Preview */}
      {topIndicators.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {topIndicators.map((ind, i) => (
            <span
              key={i}
              className="inline-flex items-center gap-1.5 text-[11px] font-medium px-2.5 py-1 rounded-lg bg-white/75 dark:bg-silver-800/70 border border-silver-200 dark:border-silver-700 text-silver-700 dark:text-silver-300"
            >
              <AlertCircle className="w-3 h-3 text-amber-500 shrink-0" />
              {ind.title}
            </span>
          ))}
        </div>
      )}

      {/* Footer Metadata & Action */}
      <div className="pt-2 border-t border-silver-200/70 dark:border-silver-800 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-silver-500 dark:text-silver-400">
          <span className="inline-flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5" />
            {officialLabel}
          </span>
          <span className="inline-flex items-center gap-1">
            <CalendarClock className="w-3.5 h-3.5" />
            {formatDateTime(record.created_at)}
          </span>
          <span className="hidden md:inline truncate max-w-[230px]" title={record.verification_method}>
            {record.verification_method}
          </span>
        </div>

        <button
          id={`view-report-${record.id}`}
          onClick={() => navigate(`/reports/${record.id}`)}
          className="btn-platinum px-4 py-2 rounded-xl text-xs font-semibold inline-flex items-center gap-1.5 shrink-0"
        >
          View Detailed Report
          <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
    </motion.div>
  );
}
