import React from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  FileSearch,
  GraduationCap,
  IdCard,
  Lock,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
} from "lucide-react";
import { BrandLogo } from "../components/BrandLogo";
import { useTheme } from "../context/ThemeContext";
import { useAuth } from "../context/AuthContext";

const CAPABILITIES = [
  {
    icon: FileSearch,
    title: "Document Forensics",
    desc: "Inspect PDF revisions, font mixing, hidden micro-text, DOCX XML properties, and metadata inversions.",
  },
  {
    icon: Sparkles,
    title: "AI & Manipulation Detection",
    desc: "Error Level Analysis heatmaps, spatial noise variance, 2D FFT spectral checks, and linguistic AI heuristics.",
  },
  {
    icon: IdCard,
    title: "Identity Proof Checks",
    desc: "Consent-gated inspection for Aadhaar (Verhoeff), PAN, Driving Licence, Voter ID, and Passport MRZ digits.",
  },
  {
    icon: GraduationCap,
    title: "Marks Card Verification",
    desc: "Extracts student details, subject marks, and verifies whether individual scores add up to declared totals.",
  },
];

export function LandingPage() {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();

  return (
    <div className="relative min-h-screen overflow-hidden">
      <div className="ambient-canvas">
        <div className="ambient-orb light-orb-1" />
        <div className="ambient-orb light-orb-2" />
      </div>

      {/* Header */}
      <header className="relative z-10 max-w-6xl mx-auto px-5 sm:px-8 h-20 flex items-center justify-between">
        <BrandLogo size={36} subtitle />
        <div className="flex items-center gap-3">
          <button onClick={toggleTheme} className="p-2.5 rounded-xl btn-silver" aria-label="Toggle theme">
            {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          {user ? (
            <button onClick={() => navigate("/dashboard")} className="btn-platinum px-5 py-2.5 rounded-xl text-xs font-semibold">
              Open Dashboard
            </button>
          ) : (
            <>
              <button onClick={() => navigate("/auth?mode=login")} className="btn-silver px-4 py-2.5 rounded-xl text-xs font-semibold hidden sm:inline-flex">
                Sign in
              </button>
              <button onClick={() => navigate("/auth?mode=register")} className="btn-platinum px-5 py-2.5 rounded-xl text-xs font-semibold">
                Get Started
              </button>
            </>
          )}
        </div>
      </header>

      {/* Hero */}
      <main className="relative z-10 max-w-6xl mx-auto px-5 sm:px-8 pt-10 sm:pt-16 pb-20">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="lg:col-span-7"
          >
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-iris-600 dark:text-silver-400">
              Document Authenticity & Forensics
            </p>
            <h1 className="mt-4 text-4xl sm:text-5xl lg:text-[54px] font-extrabold tracking-tight leading-[1.08] text-silver-900 dark:text-silver-50">
              Trust What You See. Verify What You Receive.
            </h1>
            <p className="mt-5 text-base sm:text-lg text-silver-600 dark:text-silver-400 max-w-xl leading-relaxed">
              PROOFLY inspects PDFs, Word documents, images, identity proofs, and academic marks cards
              for digital manipulation, metadata tampering, and synthetic AI indicators — with clear,
              honest evidence reports.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <button
                onClick={() => navigate(user ? "/analyze" : "/auth?mode=register")}
                className="btn-platinum px-7 py-3.5 rounded-2xl text-sm font-semibold inline-flex items-center gap-2"
              >
                Start Verifying Free
                <ArrowRight className="w-4 h-4" />
              </button>
              <button
                onClick={() => navigate("/auth?mode=login")}
                className="btn-silver px-6 py-3.5 rounded-2xl text-sm font-semibold"
              >
                Sign in to Workspace
              </button>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-medium text-silver-500 dark:text-silver-400">
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                Deterministic forensic scoring
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Lock className="w-4 h-4 text-iris-600 dark:text-silver-300" />
                Masked ID privacy protection
              </span>
            </div>
          </motion.div>

          {/* Interactive Sample Inspection Preview Card */}
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.1 }}
            className="lg:col-span-5"
          >
            <div className="relative glass-panel rounded-3xl p-6 overflow-hidden">
              <div className="scan-beam" />
              <div className="flex items-center justify-between pb-4 border-b border-silver-200/80 dark:border-silver-800">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-widest text-silver-400">
                    Illustrative Result Card
                  </p>
                  <p className="mt-0.5 text-sm font-semibold text-silver-900 dark:text-silver-100">
                    Semester 4 Marks Card.pdf
                  </p>
                </div>
                <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800/60">
                  GREEN
                </span>
              </div>

              <div className="mt-5 space-y-4">
                <div>
                  <p className="text-xs font-bold tracking-wide text-emerald-700 dark:text-emerald-300">
                    NO OBVIOUS MANIPULATION DETECTED
                  </p>
                  <p className="mt-1 text-xs text-silver-600 dark:text-silver-400">
                    Appears consistent with a genuine document across structural font, metadata, and arithmetic checks.
                  </p>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-xl bg-silver-100/80 dark:bg-silver-800/60 p-3 border border-silver-200/70 dark:border-silver-700/60">
                    <p className="text-[10px] uppercase tracking-wider text-silver-500">Confidence</p>
                    <p className="mt-1 text-2xl font-bold font-mono text-silver-900 dark:text-silver-50">87%</p>
                  </div>
                  <div className="rounded-xl bg-silver-100/80 dark:bg-silver-800/60 p-3 border border-silver-200/70 dark:border-silver-700/60">
                    <p className="text-[10px] uppercase tracking-wider text-silver-500">Official Status</p>
                    <p className="mt-1 text-xs font-semibold text-silver-700 dark:text-silver-200">
                      Not officially verified
                    </p>
                  </div>
                </div>

                <p className="text-[11px] text-silver-500 dark:text-silver-400 leading-relaxed">
                  Illustrative preview only. Uploaded files are evaluated by PROOFLY's real Python forensics engine — never random numbers.
                </p>
              </div>
            </div>
          </motion.div>
        </div>

        {/* Capabilities */}
        <section className="mt-20">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {CAPABILITIES.map(({ icon: Icon, title, desc }, i) => (
              <motion.div
                key={title}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.35, delay: 0.15 + i * 0.06 }}
                className="glass-panel glass-panel-hover rounded-2xl p-5"
              >
                <div className="w-10 h-10 rounded-xl bg-iris-50 dark:bg-silver-800 border border-iris-200 dark:border-silver-700 flex items-center justify-center">
                  <Icon className="w-5 h-5 text-iris-600 dark:text-silver-200" />
                </div>
                <h2 className="mt-4 text-sm font-bold text-silver-900 dark:text-silver-50">{title}</h2>
                <p className="mt-1.5 text-xs text-silver-600 dark:text-silver-400 leading-relaxed">{desc}</p>
              </motion.div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
