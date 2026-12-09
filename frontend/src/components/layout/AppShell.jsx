import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Camera,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  MessageSquareHeart,
  Moon,
  PlusCircle,
  Settings,
  Shirt,
  ShoppingBag,
  Sparkles,
  Sun,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useTheme } from "../../context/ThemeContext";

export const NAV_ITEMS = [
  { to: "/", label: "Home", icon: Sparkles, phase: 1 },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard, phase: 3 },
  { to: "/wardrobe", label: "My Wardrobe", icon: Shirt, phase: 3 },
  { to: "/wardrobe/add", label: "Add Clothing", icon: PlusCircle, phase: 4 },
  { to: "/recommendations", label: "Outfit Stylist", icon: Sparkles, phase: 5 },
  { to: "/advisor", label: "AI Advisor", icon: MessageSquareHeart, phase: 8 },
  { to: "/try-on", label: "Virtual Try-On", icon: Camera, phase: 9 },
  { to: "/shopping", label: "Smart Shopping", icon: ShoppingBag, phase: 10 },
  { to: "/settings", label: "Profile & Settings", icon: Settings, phase: 2 },
];

export default function AppShell({ backendStatus }) {
  const { theme, toggleTheme } = useTheme();
  const { user, profile, logout } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const navigate = useNavigate();

  const isConnected = backendStatus?.status === "ok";

  const handleLogout = async () => {
    await logout();
    setMobileMenuOpen(false);
    navigate("/auth");
  };

  return (
    <div className="min-h-screen flex flex-col md:flex-row bg-stone-50 dark:bg-zinc-950 transition-colors duration-200">
      {/* Mobile Top Bar */}
      <header className="md:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 border-b border-stone-200 dark:border-zinc-800 bg-white/90 dark:bg-zinc-900/90 backdrop-blur">
        <div className="flex items-center gap-2">
          <span className="h-8 w-8 rounded-full bg-stone-900 dark:bg-amber-400 text-white dark:text-zinc-950 flex items-center justify-center font-serif font-bold text-sm">
            SM
          </span>
          <span className="font-serif text-lg font-semibold tracking-tight">StyleMate AI</span>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="p-2 rounded-lg border border-stone-200 dark:border-zinc-700 hover:bg-stone-100 dark:hover:bg-zinc-800"
          >
            {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
          <button
            type="button"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
            aria-label="Toggle navigation menu"
            className="p-2 rounded-lg border border-stone-200 dark:border-zinc-700"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>
      </header>

      {/* Sidebar */}
      <aside
        className={`${
          mobileMenuOpen ? "block" : "hidden"
        } md:flex md:w-64 md:flex-col md:fixed md:inset-y-0 border-r border-stone-200 dark:border-zinc-800 bg-white dark:bg-zinc-900 z-20`}
      >
        <div className="hidden md:flex items-center justify-between px-5 py-5 border-b border-stone-200 dark:border-zinc-800">
          <div className="flex items-center gap-2.5">
            <span className="h-9 w-9 rounded-full bg-stone-900 dark:bg-amber-400 text-white dark:text-zinc-950 flex items-center justify-center font-serif font-bold">
              SM
            </span>
            <div>
              <p className="font-serif text-lg font-semibold leading-none">StyleMate AI</p>
              <p className="text-[11px] text-stone-500 dark:text-zinc-400 mt-1">
                Personal AI Stylist
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label="Toggle theme"
            className="p-2 rounded-lg text-stone-600 dark:text-zinc-300 hover:bg-stone-100 dark:hover:bg-zinc-800 transition"
          >
            {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition ${
                  isActive
                    ? "bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 shadow-sm"
                    : "text-stone-600 dark:text-zinc-300 hover:bg-stone-100 dark:hover:bg-zinc-800/80"
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        {/* User Account & Live Backend Status */}
        <div className="p-4 border-t border-stone-200 dark:border-zinc-800 space-y-2.5">
          {user ? (
            <div className="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-stone-100 dark:bg-zinc-800/70">
              <div className="min-w-0">
                <p className="text-xs font-semibold text-stone-900 dark:text-white truncate">
                  {profile?.display_name || user.displayName || "Signed In"}
                </p>
                <p className="text-[11px] text-stone-500 dark:text-zinc-400 truncate">
                  {user.email}
                </p>
              </div>
              <button
                type="button"
                onClick={handleLogout}
                title="Sign out"
                className="p-1.5 rounded-lg text-stone-600 dark:text-zinc-300 hover:bg-stone-200 dark:hover:bg-zinc-700 transition"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <NavLink
              to="/auth"
              onClick={() => setMobileMenuOpen(false)}
              className="flex items-center justify-center gap-2 w-full py-2 rounded-xl bg-stone-900 text-white dark:bg-amber-400 dark:text-zinc-950 text-xs font-semibold hover:opacity-90 transition"
            >
              <LogIn className="w-3.5 h-3.5" />
              Sign In / Sign Up
            </NavLink>
          )}

          <div className="flex items-center gap-2 text-xs px-3 py-2 rounded-lg bg-stone-100 dark:bg-zinc-800/70">
            <span
              className={`h-2 w-2 rounded-full ${
                isConnected ? "bg-emerald-500" : "bg-amber-500 animate-pulse"
              }`}
            />
            <span className="text-stone-700 dark:text-zinc-300 font-medium">
              {isConnected ? `API Online (v${backendStatus.version})` : "Checking API..."}
            </span>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 md:pl-64">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
