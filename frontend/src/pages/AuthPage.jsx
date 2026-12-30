import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowLeft, Eye, EyeOff, Loader2, Lock, Mail, Building2, User as UserIcon } from "lucide-react";
import { BrandLogo } from "../components/BrandLogo";
import { useAuth } from "../context/AuthContext";

export function AuthPage() {
  const [searchParams] = useSearchParams();
  const initialMode = searchParams.get("mode") === "register" ? "register" : "login";
  const [mode, setMode] = useState(initialMode);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [organization, setOrganization] = useState("");
  const [password, setPassword] = useState("");
  const [showPwd, setShowPwd] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "register") {
        await register(fullName, email, password, organization);
      } else {
        await login(email, password);
      }
      navigate("/dashboard");
    } catch (err) {
      setError(err.response?.data?.detail || "Authentication failed. Please check your details and backend connection.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative min-h-screen flex items-center justify-center px-4 py-12">
      <div className="ambient-canvas">
        <div className="ambient-orb light-orb-1" />
        <div className="ambient-orb light-orb-2" />
      </div>

      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        className="relative z-10 w-full max-w-md"
      >
        <button
          onClick={() => navigate("/")}
          className="mb-5 inline-flex items-center gap-1.5 text-xs font-medium text-silver-500 hover:text-silver-900 dark:hover:text-silver-100 transition-colors"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to home
        </button>

        <div className="glass-panel rounded-3xl p-7 sm:p-8">
          <div className="flex flex-col items-center text-center mb-6">
            <BrandLogo size={40} />
            <h1 className="mt-4 text-xl font-bold text-silver-900 dark:text-silver-50">
              {mode === "register" ? "Create your PROOFLY account" : "Welcome back"}
            </h1>
            <p className="mt-1 text-xs text-silver-500 dark:text-silver-400">
              {mode === "register"
                ? "Securely manage your document verification workspace"
                : "Sign in to access your analysis dashboard & reports"}
            </p>
          </div>

          <div className="grid grid-cols-2 p-1 rounded-xl bg-silver-100 dark:bg-silver-800/80 mb-6 border border-silver-200/70 dark:border-silver-700/70">
            <button
              type="button"
              onClick={() => {
                setMode("login");
                setError("");
              }}
              className={`py-2 rounded-lg text-xs font-semibold transition-all ${
                mode === "login"
                  ? "bg-white dark:bg-silver-700 text-silver-900 dark:text-white shadow-sm"
                  : "text-silver-500 dark:text-silver-400"
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("register");
                setError("");
              }}
              className={`py-2 rounded-lg text-xs font-semibold transition-all ${
                mode === "register"
                  ? "bg-white dark:bg-silver-700 text-silver-900 dark:text-white shadow-sm"
                  : "text-silver-500 dark:text-silver-400"
              }`}
            >
              Create Account
            </button>
          </div>

          {error && (
            <div className="mb-4 px-3.5 py-2.5 rounded-xl bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-800/60 text-xs text-rose-700 dark:text-rose-300">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "register" && (
              <>
                <div>
                  <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
                    Full Name
                  </label>
                  <div className="relative">
                    <UserIcon className="w-4 h-4 text-silver-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      required
                      minLength={2}
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Aarav Sharma"
                      className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm focus:outline-none focus:ring-2 focus:ring-iris-400/50 dark:focus:ring-silver-500"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
                    Organization (optional)
                  </label>
                  <div className="relative">
                    <Building2 className="w-4 h-4 text-silver-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="text"
                      value={organization}
                      onChange={(e) => setOrganization(e.target.value)}
                      placeholder="University / Company"
                      className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm focus:outline-none focus:ring-2 focus:ring-iris-400/50 dark:focus:ring-silver-500"
                    />
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-silver-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm focus:outline-none focus:ring-2 focus:ring-iris-400/50 dark:focus:ring-silver-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-silver-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPwd ? "text" : "password"}
                  required
                  minLength={mode === "register" ? 8 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={mode === "register" ? "Minimum 8 characters" : "Enter your password"}
                  className="w-full pl-10 pr-10 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm focus:outline-none focus:ring-2 focus:ring-iris-400/50 dark:focus:ring-silver-500"
                />
                <button
                  type="button"
                  onClick={() => setShowPwd((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-silver-400 hover:text-silver-700 dark:hover:text-silver-200"
                >
                  {showPwd ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full btn-platinum py-3 rounded-xl text-sm font-semibold flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
              {mode === "register" ? "Create Account" : "Sign In"}
            </button>
          </form>
        </div>
      </motion.div>
    </div>
  );
}
