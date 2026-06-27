import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Search, Trash2, RefreshCw } from "lucide-react";
import Layout from "../components/Layout";
import { VerdictBadge } from "../components/common";
import { ScanAPI, Scan } from "../lib/api";

const filters = ["all", "real", "fake", "uncertain"];

export default function History() {
  const [items, setItems] = useState<Scan[]>([]);
  const [total, setTotal] = useState(0);
  const [q, setQ] = useState("");
  const [verdict, setVerdict] = useState("all");
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    ScanAPI.history({ q: q || undefined, verdict: verdict === "all" ? undefined : verdict, limit: 50 })
      .then((d) => { setItems(d.items); setTotal(d.total); })
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); /* eslint-disable-next-line */ }, [verdict]);
  useEffect(() => { const t = setTimeout(load, 350); return () => clearTimeout(t); /* eslint-disable-next-line */ }, [q]);

  const remove = async (id: string) => { await ScanAPI.remove(id); setItems((x) => x.filter((s) => s.id !== id)); setTotal((t) => t - 1); };
  const reanalyze = async (id: string) => { const s = await ScanAPI.reanalyze(id); setItems((x) => x.map((it) => (it.id === id ? s : it))); };

  return (
    <Layout>
      <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
        <div>
          <h1 className="font-display text-3xl font-bold">Scan history</h1>
          <p className="text-slate-400 mt-1 mono text-sm">{total} total scans</p>
        </div>
      </div>

      <div className="flex flex-wrap gap-3 mb-5">
        <div className="glass flex items-center gap-2 px-4 flex-1 min-w-[220px]">
          <Search size={16} className="text-slate-500" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search by file name…"
                 className="bg-transparent outline-none py-3 w-full mono text-sm" />
        </div>
        <div className="flex gap-1 glass p-1">
          {filters.map((f) => (
            <button key={f} onClick={() => setVerdict(f)}
              className={`px-4 py-2 rounded-lg text-sm capitalize transition ${verdict === f ? "bg-cyber-500/20 text-cyber-300" : "text-slate-400 hover:text-cyber-300"}`}>
              {f}
            </button>
          ))}
        </div>
      </div>

      <div className="glass divide-y divide-cyber-500/10">
        {loading ? (
          <p className="p-8 text-center text-slate-400">Loading…</p>
        ) : items.length === 0 ? (
          <p className="p-8 text-center text-slate-400">No scans match your filters.</p>
        ) : (
          items.map((s) => (
            <div key={s.id} className="flex items-center justify-between gap-4 p-4 hover:bg-cyber-500/5 transition">
              <Link to={`/results/${s.id}`} className="flex-1 min-w-0">
                <div className="truncate font-medium">{s.file_name}</div>
                <div className="text-xs text-slate-500 mono">{new Date(s.created_at).toLocaleString()} · {s.duration_seconds.toFixed(1)}s · {s.processing_ms}ms</div>
              </Link>
              <span className="mono text-sm text-slate-400 hidden sm:block">{Math.round(s.fake_probability * 100)}% fake</span>
              <VerdictBadge verdict={s.verdict} />
              <div className="flex gap-1">
                <button onClick={() => reanalyze(s.id)} title="Re-analyze" className="p-2 rounded-lg hover:bg-cyber-500/10 text-slate-400 hover:text-cyber-300"><RefreshCw size={16} /></button>
                <button onClick={() => remove(s.id)} title="Delete" className="p-2 rounded-lg hover:bg-red-500/10 text-slate-400 hover:text-signal-fake"><Trash2 size={16} /></button>
              </div>
            </div>
          ))
        )}
      </div>
    </Layout>
  );
}
