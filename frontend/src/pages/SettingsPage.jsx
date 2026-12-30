import React, { useEffect, useState } from "react";
import { CheckCircle2, Cpu, Loader2, Save } from "lucide-react";
import { api } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const { theme, setTheme } = useTheme();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [organization, setOrganization] = useState(user?.organization || "");
  const [roleTitle, setRoleTitle] = useState(user?.role_title || "");
  const [autoDeleteDays, setAutoDeleteDays] = useState(user?.auto_delete_days ?? 30);
  const [maskIds, setMaskIds] = useState(user?.mask_sensitive_ids ?? true);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState("");
  const [caps, setCaps] = useState(null);

  useEffect(() => {
    api.get("/api/system/capabilities").then((res) => setCaps(res.data)).catch(() => {});
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSavedMsg("");
    try {
      const pRes = await api.patch("/api/auth/profile", {
        full_name: fullName,
        organization,
        role_title: roleTitle,
      });
      const sRes = await api.patch("/api/auth/settings", {
        theme,
        auto_delete_days: Number(autoDeleteDays),
        mask_sensitive_ids: maskIds,
      });
      refreshUser(sRes.data || pRes.data);
      setSavedMsg("Profile and security settings saved.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-silver-500 dark:text-silver-400">
          Preferences & Privacy
        </p>
        <h1 className="mt-1 text-2xl sm:text-3xl font-bold tracking-tight text-silver-900 dark:text-silver-50">
          Profile & Settings
        </h1>
      </div>

      <form onSubmit={handleSave} className="glass-panel rounded-2xl p-6 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
              Full Name
            </label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
              Organization
            </label>
            <input
              type="text"
              value={organization}
              onChange={(e) => setOrganization(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
              Role
            </label>
            <input
              type="text"
              value={roleTitle}
              onChange={(e) => setRoleTitle(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-silver-700 dark:text-silver-300 mb-1.5">
              Auto-Delete Uploaded Files After (days)
            </label>
            <select
              value={autoDeleteDays}
              onChange={(e) => setAutoDeleteDays(Number(e.target.value))}
              className="w-full px-3.5 py-2.5 rounded-xl bg-white/80 dark:bg-silver-900/60 border border-silver-300 dark:border-silver-700 text-sm"
            >
              <option value={1}>1 day (Strict privacy)</option>
              <option value={7}>7 days</option>
              <option value={30}>30 days (Recommended)</option>
              <option value={90}>90 days</option>
              <option value={0}>Keep until manually deleted</option>
            </select>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 pt-2 border-t border-silver-200/70 dark:border-silver-800">
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <span className="text-xs font-semibold text-silver-700 dark:text-silver-300">Appearance:</span>
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${
                  theme === "light"
                    ? "bg-silver-900 text-white border-silver-900"
                    : "btn-silver"
                }`}
              >
                Luxury Silver (Light)
              </button>
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border ${
                  theme === "dark"
                    ? "bg-silver-100 text-silver-950 border-silver-100"
                    : "btn-silver"
                }`}
              >
                Obsidian Titanium (Dark)
              </button>
            </div>

            <label className="flex items-center gap-2 text-xs text-silver-600 dark:text-silver-300 cursor-pointer">
              <input
                type="checkbox"
                checked={maskIds}
                onChange={(e) => setMaskIds(e.target.checked)}
                className="accent-iris-600 w-4 h-4"
              />
              Always mask sensitive ID numbers (Aadhaar, PAN, Passport) in UI and logs
            </label>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="btn-platinum px-6 py-2.5 rounded-xl text-sm font-semibold inline-flex items-center gap-2 disabled:opacity-60"
          >
            {saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
            Save Settings
          </button>
        </div>

        {savedMsg && (
          <p className="text-xs font-medium text-emerald-600 dark:text-emerald-400 inline-flex items-center gap-1.5">
            <CheckCircle2 className="w-4 h-4" /> {savedMsg}
          </p>
        )}
      </form>

      {/* Engine Capabilities */}
      <div className="glass-panel rounded-2xl p-6 space-y-4">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-bold text-silver-900 dark:text-silver-50 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-iris-600 dark:text-silver-300" />
            Detection Engine Capabilities
          </h2>
          {caps && (
            <span className="text-[11px] font-mono text-silver-500">
              DB: {caps.database_backend} • Max {caps.max_upload_mb} MB
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {(caps?.engines || []).map((eng) => (
            <div
              key={eng.name}
              className="p-3.5 rounded-xl bg-silver-100/60 dark:bg-silver-800/40 border border-silver-200/70 dark:border-silver-700/60"
            >
              <div className="flex items-center justify-between gap-2">
                <p className="text-xs font-bold text-silver-900 dark:text-silver-100">{eng.name}</p>
                <span
                  className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                    eng.status === "active"
                      ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                      : "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300"
                  }`}
                >
                  {eng.mode}
                </span>
              </div>
              <p className="mt-1 text-[11px] text-silver-500 dark:text-silver-400">{eng.detail}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
