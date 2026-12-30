import React from "react";
import { motion } from "framer-motion";
import { ScanLine } from "lucide-react";

export function ScanningOverlay({ label = "Running forensic authenticity checks..." }) {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="relative overflow-hidden glass-panel rounded-2xl p-8 flex flex-col items-center justify-center text-center min-h-[200px]"
    >
      <div className="scan-beam" />
      <div className="relative w-14 h-14 rounded-2xl bg-iris-50 dark:bg-silver-800 border border-iris-200 dark:border-silver-600 flex items-center justify-center mb-4">
        <ScanLine className="w-7 h-7 text-iris-600 dark:text-silver-100 animate-pulse" />
      </div>
      <h3 className="text-base font-semibold text-silver-900 dark:text-silver-50">
        {label}
      </h3>
      <p className="mt-1.5 text-xs text-silver-500 dark:text-silver-400 max-w-md">
        Inspecting metadata headers, structural font integrity, compression residuals (ELA),
        noise variance, and domain format checksums.
      </p>
      <div className="mt-5 w-48 h-1.5 rounded-full bg-silver-200 dark:bg-silver-800 overflow-hidden">
        <motion.div
          className="h-full rounded-full bg-gradient-to-r from-silver-500 via-iris-500 to-silver-400 dark:from-silver-400 dark:via-white dark:to-silver-500"
          initial={{ x: "-100%" }}
          animate={{ x: "100%" }}
          transition={{ duration: 1.35, repeat: Infinity, ease: "easeInOut" }}
          style={{ width: "55%" }}
        />
      </div>
    </motion.div>
  );
}
