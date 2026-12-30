import React from "react";
import { AlertTriangle, CheckCircle2, HelpCircle, ShieldAlert, Info } from "lucide-react";

const VERDICT_STYLES = {
  GREEN: {
    wrap: "bg-emerald-50/90 text-emerald-800 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800/70",
    dot: "bg-emerald-500",
    bar: "bg-emerald-500",
    icon: CheckCircle2,
    short: "Consistent",
  },
  RED: {
    wrap: "bg-rose-50/90 text-rose-800 border-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800/70",
    dot: "bg-rose-500",
    bar: "bg-rose-500",
    icon: ShieldAlert,
    short: "Strong Indicators",
  },
  YELLOW: {
    wrap: "bg-amber-50/90 text-amber-800 border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800/70",
    dot: "bg-amber-500",
    bar: "bg-amber-500",
    icon: AlertTriangle,
    short: "Suspicious",
  },
  GREY: {
    wrap: "bg-slate-100/90 text-slate-700 border-slate-300 dark:bg-slate-800/60 dark:text-slate-300 dark:border-slate-700",
    dot: "bg-slate-400",
    bar: "bg-slate-400",
    icon: HelpCircle,
    short: "Unable to Analyse",
  },
};

export function getVerdictStyle(color) {
  return VERDICT_STYLES[color] || VERDICT_STYLES.GREY;
}

export function StatusBadge({ color = "GREY", label }) {
  const s = getVerdictStyle(color);
  const Icon = s.icon;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border whitespace-nowrap ${s.wrap}`}
    >
      <Icon className="w-3.5 h-3.5 shrink-0" />
      {label || s.short}
    </span>
  );
}

export function DemoModeBanner({ text }) {
  return (
    <div className="flex items-start gap-2.5 px-3.5 py-2.5 rounded-xl bg-iris-50/80 dark:bg-silver-800/70 border border-iris-200/80 dark:border-silver-700 text-xs text-silver-700 dark:text-silver-300">
      <Info className="w-4 h-4 text-iris-600 dark:text-silver-300 shrink-0 mt-0.5" />
      <span>
        <strong className="font-semibold text-silver-900 dark:text-silver-100">
          Demo / Local Forensic Mode:
        </strong>{" "}
        {text ||
          "Official government or university APIs are not connected in this environment. Scores reflect real local forensic checks only — not official issuance confirmation."}
      </span>
    </div>
  );
}
