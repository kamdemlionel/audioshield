import { ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ShieldCheck, LayoutDashboard, Waves, History, Code2, LogOut, Settings, Sun, Moon } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import Background from "./Background";

const navItems = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/analyze", label: "Analyze", icon: Waves },
  { to: "/history", label: "History", icon: History },
  { to: "/api-docs", label: "API", icon: Code2 },
];

export default function Layout({ children, scanning = false }: { children: ReactNode; scanning?: boolean }) {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const loc = useLocation();
  const nav = useNavigate();

  return (
    <div className="relative min-h-screen">
      <Background scanning={scanning} />
      <header className="sticky top-0 z-20 border-b border-cyber-500/15 backdrop-blur-xl bg-ink/60">
        <div className="mx-auto max-w-7xl px-4 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 font-display font-semibold text-lg">
            <ShieldCheck className="text-cyber-400" />
            <span className="text-gradient">AudioShield</span>
          </Link>
          {user && (
            <nav className="hidden md:flex items-center gap-1">
              {navItems.map((n) => {
                const active = loc.pathname.startsWith(n.to);
                return (
                  <Link
                    key={n.to}
                    to={n.to}
                    className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition ${
                      active ? "bg-cyber-500/15 text-cyber-300" : "text-slate-300 hover:text-cyber-300"
                    }`}
                  >
                    <n.icon size={16} /> {n.label}
                  </Link>
                );
              })}
              {user.is_admin && (
                <Link to="/admin" className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-slate-300 hover:text-cyber-300">
                  <Settings size={16} /> Admin
                </Link>
              )}
            </nav>
          )}
          <div className="flex items-center gap-3">
            <button
              onClick={toggleTheme}
              aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
              className="btn-ghost grid place-items-center !p-2.5"
            >
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            </button>
            {user ? (
              <>
                <span className="hidden sm:block text-sm text-slate-400 mono">{user.email}</span>
                <button onClick={() => { logout(); nav("/"); }} className="btn-ghost flex items-center gap-2 !py-2 !px-3 text-sm">
                  <LogOut size={15} /> Logout
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn-ghost !py-2 !px-3 text-sm">Login</Link>
                <Link to="/register" className="btn-primary !py-2 !px-3 text-sm">Get started</Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-7xl px-4 py-8">{children}</main>

      <footer className="relative z-10 border-t border-cyber-500/10 mt-16">
        <div className="mx-auto max-w-7xl px-4 py-6 text-sm text-slate-500 flex flex-wrap justify-between gap-2">
          <span>© {new Date().getFullYear()} AudioShield — forensic audio intelligence</span>
          <span className="mono">Detection is probabilistic. Corroborate critical decisions.</span>
        </div>
      </footer>
    </div>
  );
}
