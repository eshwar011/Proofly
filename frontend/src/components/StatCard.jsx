import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";

export function StatCard({ title, value, subtitle, icon: Icon, delay = 0, accent = "silver" }) {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    const target = Number(value) || 0;
    const duration = 550;
    const start = performance.now();
    let raf;

    const tick = (now) => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(eased * target));
      if (progress < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value]);

  const iconBg = {
    silver: "bg-silver-100 text-silver-700 dark:bg-silver-800 dark:text-silver-200 border-silver-200 dark:border-silver-700",
    emerald: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800/60",
    amber: "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border-amber-200 dark:border-amber-800/60",
    rose: "bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300 border-rose-200 dark:border-rose-800/60",
    iris: "bg-iris-50 text-iris-600 dark:bg-silver-800 dark:text-silver-200 border-iris-200 dark:border-silver-700",
  }[accent];

  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay }}
      className="glass-panel glass-panel-hover rounded-2xl p-5"
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-silver-500 dark:text-silver-400">
            {title}
          </p>
          <p className="mt-2 text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50 font-mono">
            {display}
          </p>
          {subtitle && (
            <p className="mt-1.5 text-xs text-silver-500 dark:text-silver-400">{subtitle}</p>
          )}
        </div>
        {Icon && (
          <div className={`w-10 h-10 rounded-xl flex items-center justify-center border shrink-0 ${iconBg}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
    </motion.div>
  );
}
