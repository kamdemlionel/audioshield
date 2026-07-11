
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ShieldCheck, Sun, Moon } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import Background from "../components/Background";

function AuthShell({ title, children }: { title: string; children: React.ReactNode }) {
  const { theme, toggleTheme } = useTheme();
  return (
    <div className="relative min-h-screen flex items-center justify-center px-4">
      <Background />
      <button
        onClick={toggleTheme}
        aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
        className="btn-ghost grid place-items-center !p-2.5 absolute top-4 right-4 z-20"
      >
        {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
      </button>
      <motion.div
        initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
        className="glass relative z-10 w-full max-w-md p-8"
      >
        <Link to="/" className="flex items-center gap-2 font-display font-semibold text-lg justify-center mb-2">
          <ShieldCheck className="text-cyber-400" /> <span className="text-gradient">AudioShield</span>
        </Link>
        <h1 className="font-display text-2xl font-bold text-center mb-6">{title}</h1>
        {children}
      </motion.div>
    </div>
  );
}

const inputCls =
  "w-full bg-ink/60 border border-cyber-500/20 rounded-lg px-4 py-3 mt-1 outline-none focus:border-cyber-400 transition mono text-sm";

export function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setErr(""); setBusy(true);
    try { await login(email, password); nav("/dashboard"); }
    catch (e: any) { setErr(e?.response?.data?.detail ?? "Login failed"); }
    finally { setBusy(false); }
  };

  return (
    <AuthShell title="Welcome back">
      <div className="space-y-4">
        <label className="block text-sm text-slate-300">Email
          <input className={inputCls} type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="block text-sm text-slate-300">Password
          <input className={inputCls} type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                 onKeyDown={(e) => e.key === "Enter" && submit()} />
        </label>
        {err && <p className="text-signal-fake text-sm">{err}</p>}
        <button onClick={submit} disabled={busy} className="btn-primary w-full">
          {busy ? "Signing in…" : "Sign in"}
        </button>
        <p className="text-center text-sm text-slate-400">
          No account? <Link to="/register" className="text-cyber-300">Create one</Link>
        </p>
      </div>
    </AuthShell>
  );
}

export function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setErr(""); setBusy(true);
    try { await register(email, password, fullName); nav("/dashboard"); }
    catch (e: any) { setErr(e?.response?.data?.detail ?? "Registration failed"); }
    finally { setBusy(false); }
  };

  return (
    <AuthShell title="Create your account">
      <div className="space-y-4">
        <label className="block text-sm text-slate-300">Full name
          <input className={inputCls} value={fullName} onChange={(e) => setFullName(e.target.value)} />
        </label>
        <label className="block text-sm text-slate-300">Email
          <input className={inputCls} type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="block text-sm text-slate-300">Password <span className="text-slate-500">(min 8 chars)</span>
          <input className={inputCls} type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                 onKeyDown={(e) => e.key === "Enter" && submit()} />
        </label>
        {err && <p className="text-signal-fake text-sm">{err}</p>}
        <button onClick={submit} disabled={busy} className="btn-primary w-full">
          {busy ? "Creating…" : "Create account"}
        </button>
        <p className="text-center text-sm text-slate-400">
          Already registered? <Link to="/login" className="text-cyber-300">Sign in</Link>
        </p>
      </div>
    </AuthShell>
  );
}

