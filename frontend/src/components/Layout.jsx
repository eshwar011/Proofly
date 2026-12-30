import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  FileCheck2,
  GraduationCap,
  History,
  IdCard,
  Image as ImageIcon,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  Sun,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { BrandLogo } from "./BrandLogo";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/analyze", label: "Analyze Documents", icon: FileCheck2 },
  { to: "/verify-id", label: "ID Verification", icon: IdCard },
  { to: "/verify-academic", label: "Marks & Certificates", icon: GraduationCap },
  { to: "/image-detect", label: "AI Image Forensics", icon: ImageIcon },
  { to: "/history", label: "History & Reports", icon: History },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout({ children }) {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  const sidebarContent = (
    <div className="flex flex-col h-full">
      <div className="px-5 py-6 flex items-center justify-between">
        <button onClick={() => navigate("/dashboard")} className="text-left">
          <BrandLogo size={34} subtitle />
        </button>
        <button
          className="lg:hidden p-1.5 rounded-lg text-silver-500 hover:bg-silver-200/60"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 px-3 space-y-1 overflow-y-auto">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                isActive
                  ? "bg-silver-900 text-white shadow-sm dark:bg-silver-100 dark:text-silver-950"
                  : "text-silver-600 hover:text-silver-900 hover:bg-white/70 dark:text-silver-400 dark:hover:text-silver-100 dark:hover:bg-silver-800/60"
              }`
            }
          >
            <Icon className="w-[18px] h-[18px] shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="p-3 mt-auto border-t border-silver-200/70 dark:border-silver-800/80 space-y-2">
        <div className="px-3 py-2.5 rounded-xl bg-silver-100/70 dark:bg-silver-800/50 border border-silver-200/70 dark:border-silver-700/60">
          <p className="text-xs font-semibold text-silver-900 dark:text-silver-100 truncate">
            {user?.full_name || "User"}
          </p>
          <p className="text-[11px] text-silver-500 dark:text-silver-400 truncate">
            {user?.email || ""}
          </p>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold text-silver-600 hover:text-rose-600 hover:bg-rose-50/80 dark:text-silver-400 dark:hover:text-rose-300 dark:hover:bg-rose-950/40 transition-colors"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="relative min-h-screen flex">
      {/* Ambient background */}
      <div className="ambient-canvas">
        <div className="ambient-orb light-orb-1" />
        <div className="ambient-orb light-orb-2" />
      </div>

      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 z-30 glass-panel border-y-0 border-l-0">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-silver-950/40 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-72 max-w-[82vw] glass-panel h-full z-10">{sidebarContent}</aside>
        </div>
      )}

      {/* Main Content */}
      <div className="relative z-10 flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 glass-panel border-x-0 border-t-0 px-4 sm:px-8 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              className="lg:hidden p-2 rounded-xl btn-silver"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="w-4 h-4" />
            </button>
            <p className="text-xs sm:text-sm font-medium text-silver-500 dark:text-silver-400 hidden sm:block">
              Trust What You See. Verify What You Receive.
            </p>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              id="theme-toggle-btn"
              onClick={toggleTheme}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              className="p-2.5 rounded-xl btn-silver"
            >
              {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <button
              onClick={() => navigate("/analyze")}
              className="btn-platinum px-4 py-2 rounded-xl text-xs font-semibold hidden sm:inline-flex items-center gap-1.5"
            >
              <FileCheck2 className="w-3.5 h-3.5" />
              Quick Upload
            </button>
          </div>
        </header>

        <main className="flex-1 px-4 sm:px-8 py-6 sm:py-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
