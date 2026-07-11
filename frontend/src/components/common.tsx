import { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { AlertTriangle, ShieldAlert, ShieldCheck, ShieldQuestion } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { accentPalette } from "../lib/theme-colors";

export function ProtectedRoute({ children, admin = false }: { children: ReactNode; admin?: boolean }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center text-slate-400">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (admin && !user.is_admin) return <Navigate to="/dashboard" replace />;
  return <>{children}</>;
}

export function DemoBanner() {
  return (
    <div className="glass border-signal-warn/40 !bg-amber-500/5 flex items-start gap-3 p-4 mb-6">
      <AlertTriangle className="text-signal-warn shrink-0 mt-0.5" size={20} />
      <div className="text-sm">
        <p className="font-semibold text-signal-warn">Demo mode — no trained weights loaded</p>
        <p className="text-slate-300">
          Verdicts below are illustrative and <span className="font-semibold">not validated</span>. Train the
          CNN/Transformer on ASVspoof (see <span className="mono">backend/app/ml/train.py</span>) and drop the
          <span className="mono"> .pt</span> files into the weights directory to enable real detection.
        </p>
      </div>
    </div>
  );
}

export function VerdictBadge({ verdict }: { verdict: string | null }) {
  const { theme } = useTheme();
  const p = accentPalette(theme);
  const map: Record<string, { color: string; bg: string; icon: typeof ShieldCheck; text: string }> = {
    real: { color: p.green, bg: `${p.green}1f`, icon: ShieldCheck, text: "Authentic" },
    fake: { color: p.red, bg: `${p.red}1f`, icon: ShieldAlert, text: "AI-Generated" },
    uncertain: { color: p.amber, bg: `${p.amber}1f`, icon: ShieldQuestion, text: "Uncertain" },
  };
  const v = map[verdict ?? "uncertain"] ?? map.uncertain;
  const Icon = v.icon;
  return (
    <span
      className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm font-semibold"
      style={{ color: v.color, background: v.bg, border: `1px solid ${v.color}40` }}
    >
      <Icon size={16} /> {v.text}
    </span>
  );
}
