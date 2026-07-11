import { useEffect, useState } from "react";
import { PieChart, Pie, Cell, ResponsiveContainer, Legend } from "recharts";
import { Users, Activity, Timer, Zap } from "lucide-react";
import Layout from "../components/Layout";
import { AdminAPI } from "../lib/api";
import { useTheme } from "../context/ThemeContext";
import { accentPalette } from "../lib/theme-colors";

export default function Admin() {
  const [stats, setStats] = useState<any>(null);
  const [users, setUsers] = useState<any[]>([]);
  const { theme } = useTheme();
  const p = accentPalette(theme);

  useEffect(() => {
    AdminAPI.stats().then(setStats).catch(() => {});
    AdminAPI.users().then(setUsers).catch(() => {});
  }, []);

  if (!stats) return <Layout><p className="text-slate-400">Loading admin data…</p></Layout>;

  const cards = [
    { label: "Users", value: stats.total_users, icon: Users, color: p.cyan },
    { label: "Total scans", value: stats.total_scans, icon: Activity, color: p.cyan2 },
    { label: "Avg latency", value: `${stats.avg_inference_latency_ms} ms`, icon: Timer, color: p.amber },
    { label: "API requests", value: stats.total_api_requests, icon: Zap, color: p.violet },
  ];
  const pie = [
    { name: "Authentic", value: stats.scans_by_verdict.real, color: p.green },
    { name: "AI-generated", value: stats.scans_by_verdict.fake, color: p.red },
    { name: "Uncertain", value: stats.scans_by_verdict.uncertain, color: p.amber },
  ];

  return (
    <Layout>
      <h1 className="font-display text-3xl font-bold mb-1">Admin console</h1>
      <p className="text-slate-400 mb-8 mono text-sm">{stats.demo_mode ? "models: demo mode" : "models: trained"}</p>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {cards.map((c) => (
          <div key={c.label} className="glass p-6 flex items-center justify-between">
            <div>
              <div className="text-sm text-slate-400">{c.label}</div>
              <div className="font-display text-2xl font-bold mt-1" style={{ color: c.color }}>{c.value}</div>
            </div>
            <c.icon style={{ color: c.color, opacity: 0.7 }} size={30} />
          </div>
        ))}
      </div>

      <div className="grid lg:grid-cols-3 gap-4">
        <div className="glass p-6">
          <h3 className="font-display font-semibold mb-4">Verdict distribution</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={pie} dataKey="value" innerRadius={50} outerRadius={80} paddingAngle={3}>
                {pie.map((p, i) => <Cell key={i} fill={p.color} />)}
              </Pie>
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="glass p-6 lg:col-span-2">
          <h3 className="font-display font-semibold mb-4">Users</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-slate-400 text-left mono text-xs uppercase">
                <tr><th className="py-2">Email</th><th>Name</th><th>Role</th><th>Scans</th><th>Joined</th></tr>
              </thead>
              <tbody className="divide-y divide-cyber-500/10">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2 mono">{u.email}</td>
                    <td>{u.full_name || "—"}</td>
                    <td>{u.is_admin ? <span className="text-cyber-300">admin</span> : "user"}</td>
                    <td className="mono">{u.scans}</td>
                    <td className="text-slate-500">{new Date(u.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </Layout>
  );
}
