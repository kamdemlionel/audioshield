import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Waves, Activity, ShieldAlert, ShieldCheck, ArrowRight } from "lucide-react";
import Layout from "../components/Layout";
import { VerdictBadge } from "../components/common";
import { ScanAPI, Scan } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { accentPalette } from "../lib/theme-colors";

export default function Dashboard() {
  const { user } = useAuth();
  const { theme } = useTheme();
  const p = accentPalette(theme);
  const [scans, setScans] = useState<Scan[]>([]);
  const [total, setTotal] = useState(0);

  useEffect(() => {
    ScanAPI.history({ limit: 6 }).then((d) => { setScans(d.items); setTotal(d.total); }).catch(() => {});
  }, []);

  const fakeCount = scans.filter((s) => s.verdict === "fake").length;
  const realCount = scans.filter((s) => s.verdict === "real").length;

  const cards = [
    { label: "Total scans", value: total, icon: Activity, color: p.cyan },
    { label: "Flagged AI-generated", value: fakeCount, icon: ShieldAlert, color: p.red },
    { label: "Verified authentic", value: realCount, icon: ShieldCheck, color: p.green },
  ];

  return (
    <Layout>
      <div className="flex flex-wrap items-end justify-between gap-4 mb-8">
        <div>
          <h1 className="font-display text-3xl font-bold">Welcome, {user?.full_name || "analyst"}</h1>
          <p className="text-slate-400 mt-1">Your forensic audio workspace.</p>
        </div>
        <Link to="/analyze" className="btn-primary flex items-center gap-2"><Waves size={18} /> New analysis</Link>
      </div>

      <div className="grid sm:grid-cols-3 gap-4 mb-8">
        {cards.map((c) => (
          <div key={c.label} className="glass p-6 flex items-center justify-between">
            <div>
              <div className="text-sm text-slate-400">{c.label}</div>
              <div className="font-display text-3xl font-bold mt-1" style={{ color: c.color }}>{c.value}</div>
            </div>
            <c.icon size={34} style={{ color: c.color, opacity: 0.7 }} />
          </div>
        ))}
      </div>

      <div className="glass p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="font-display text-xl font-semibold">Recent scans</h2>
          <Link to="/history" className="text-cyber-300 text-sm flex items-center gap-1">View all <ArrowRight size={14} /></Link>
        </div>
        {scans.length === 0 ? (
          <p className="text-slate-400 text-sm py-8 text-center">No scans yet — upload your first clip to begin.</p>
        ) : (
          <div className="divide-y divide-cyber-500/10">
            {scans.map((s) => (
              <Link key={s.id} to={`/results/${s.id}`} className="flex items-center justify-between py-3 hover:bg-cyber-500/5 rounded-lg px-2 transition">
                <div className="min-w-0">
                  <div className="truncate font-medium">{s.file_name}</div>
                  <div className="text-xs text-slate-500 mono">{new Date(s.created_at).toLocaleString()} · {s.duration_seconds.toFixed(1)}s</div>
                </div>
                <div className="flex items-center gap-4">
                  <span className="mono text-sm text-slate-400">{Math.round(s.fake_probability * 100)}% fake</span>
                  <VerdictBadge verdict={s.verdict} />
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
