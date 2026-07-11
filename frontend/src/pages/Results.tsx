import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { motion } from "framer-motion";
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell,
} from "recharts";
import { Download, Clock, RefreshCw } from "lucide-react";
import Layout from "../components/Layout";
import { DemoBanner, VerdictBadge } from "../components/common";
import ConfidenceRing from "../components/ConfidenceRing";
import { ScanAPI, Scan } from "../lib/api";
import { useTheme } from "../context/ThemeContext";
import { accentPalette, verdictColor } from "../lib/theme-colors";

export default function Results() {
  const { id } = useParams();
  const { theme } = useTheme();
  const p = accentPalette(theme);
  const [scan, setScan] = useState<Scan | null>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    if (id) ScanAPI.get(id).then(setScan).catch(() => setErr("Scan not found"));
  }, [id]);

  if (err) return <Layout><p className="text-slate-400">{err}</p></Layout>;
  if (!scan || !scan.analysis) return <Layout><p className="text-slate-400">Loading results…</p></Layout>;

  const a = scan.analysis;
  const color = verdictColor(theme, scan.verdict);

  const radarData = [
    { metric: "Spectral", value: a.forensic_metrics.spectral_consistency * 100 },
    { metric: "Modulation", value: a.forensic_metrics.voice_modulation * 100 },
    { metric: "Temporal", value: a.forensic_metrics.temporal_irregularity * 100 },
    { metric: "Prosody", value: a.forensic_metrics.prosody_naturalness * 100 },
    { metric: "Noise", value: a.forensic_metrics.noise_artifact_score * 100 },
  ];
  const modelData = a.model_scores.map((m) => ({ name: m.model_name, fake: Math.round(m.fake_probability * 100) }));

  const reanalyze = async () => { if (id) setScan(await ScanAPI.reanalyze(id)); };

  return (
    <Layout>
      {a.demo_mode && <DemoBanner />}

      <div className="flex flex-wrap items-start justify-between gap-4 mb-6">
        <div>
          <h1 className="font-display text-2xl font-bold truncate max-w-md">{scan.file_name}</h1>
          <div className="flex items-center gap-3 mt-2 text-sm text-slate-400 mono">
            <span className="flex items-center gap-1"><Clock size={14} /> {a.processing_ms} ms</span>
            <span>· {scan.duration_seconds.toFixed(1)}s</span>
            <span>· {new Date(scan.created_at).toLocaleString()}</span>
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={reanalyze} className="btn-ghost flex items-center gap-2 text-sm"><RefreshCw size={15} /> Re-analyze</button>
          <a href={ScanAPI.reportUrl(scan.id)} className="btn-primary flex items-center gap-2 text-sm"><Download size={15} /> PDF report</a>
        </div>
      </div>

      {/* Verdict + rings */}
      <div className="grid lg:grid-cols-3 gap-4 mb-4">
        <div className="glass p-6 flex flex-col items-center justify-center">
          <VerdictBadge verdict={scan.verdict} />
          <div className="mt-4"><ConfidenceRing value={a.confidence} label="Confidence" color={color} /></div>
        </div>
        <div className="glass p-6 flex flex-col items-center justify-center">
          <ConfidenceRing value={a.fake_probability} label="P(AI-generated)" color={p.red} />
        </div>
        <div className="glass p-6">
          <h3 className="font-display font-semibold mb-3">Technical analysis</h3>
          <p className="text-sm text-slate-300 leading-relaxed">{a.explanation}</p>
        </div>
      </div>

      {/* Waveform */}
      <div className="glass p-6 mb-4">
        <h3 className="font-display font-semibold mb-4">Waveform</h3>
        <div className="flex items-center gap-px h-28">
          {a.waveform.map((v, i) => (
            <div key={i} className="flex-1 rounded-sm" style={{
              height: `${Math.max(2, v * 100)}%`,
              background: `linear-gradient(180deg, ${color}, ${color}55)`,
            }} />
          ))}
        </div>
      </div>

      {/* Spectrogram + radar */}
      <div className="grid lg:grid-cols-2 gap-4 mb-4">
        <div className="glass p-6">
          <h3 className="font-display font-semibold mb-4">Mel spectrogram</h3>
          <div className="flex flex-col gap-px" style={{ height: 200 }}>
            {[...a.spectrogram].reverse().map((row, r) => (
              <div key={r} className="flex gap-px flex-1">
                {row.map((val, c) => (
                  <div key={c} className="flex-1" style={{ background: heat(val) }} />
                ))}
              </div>
            ))}
          </div>
          <p className="text-xs text-slate-500 mt-2 mono">frequency (y) × time (x), normalized energy</p>
        </div>
        <div className="glass p-6">
          <h3 className="font-display font-semibold mb-4">Forensic fingerprint</h3>
          <ResponsiveContainer width="100%" height={220}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="rgb(var(--color-cyber-400) / 0.15)" />
              <PolarAngleAxis dataKey="metric" tick={{ fill: "rgb(var(--color-slate-400))", fontSize: 12 }} />
              <Radar dataKey="value" stroke="rgb(var(--color-cyber-500))" fill="rgb(var(--color-cyber-500))" fillOpacity={0.35} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Model comparison + segments */}
      <div className="grid lg:grid-cols-2 gap-4">
        <div className="glass p-6">
          <h3 className="font-display font-semibold mb-4">Model comparison · P(fake)</h3>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={modelData} layout="vertical" margin={{ left: 20 }}>
              <XAxis type="number" domain={[0, 100]} tick={{ fill: "rgb(var(--color-slate-400))", fontSize: 12 }} />
              <YAxis type="category" dataKey="name" tick={{ fill: "rgb(var(--color-slate-300))", fontSize: 12 }} width={90} />
              <Tooltip contentStyle={{ background: "rgb(var(--color-panel))", border: "1px solid rgb(var(--color-cyber-500) / 0.3)", borderRadius: 8 }} />
              <Bar dataKey="fake" radius={[0, 6, 6, 0]}>
                {modelData.map((d, i) => <Cell key={i} fill={d.fake >= 60 ? p.red : d.fake <= 40 ? p.green : p.amber} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="glass p-6">
          <h3 className="font-display font-semibold mb-4">Suspicious segments</h3>
          {a.suspicious_segments.length === 0 ? (
            <p className="text-slate-400 text-sm py-8 text-center">No high-suspicion segments flagged.</p>
          ) : (
            <div className="space-y-2 max-h-48 overflow-y-auto pr-2">
              {a.suspicious_segments.map((s, i) => (
                <div key={i} className="flex items-center justify-between text-sm border border-cyber-500/15 rounded-lg px-3 py-2">
                  <span className="mono text-slate-300">{s.start.toFixed(1)}s – {s.end.toFixed(1)}s</span>
                  <span className="text-slate-400">{s.reason}</span>
                  <span className="mono font-semibold text-signal-fake">{Math.round(s.fake_probability * 100)}%</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}

// Map 0..1 energy to a cyan→magenta forensic heatmap.
function heat(v: number): string {
  const stops = [
    [8, 14, 32], [14, 60, 110], [34, 211, 238], [240, 230, 140], [239, 68, 68],
  ];
  const x = Math.max(0, Math.min(1, v)) * (stops.length - 1);
  const i = Math.floor(x), f = x - i;
  const a = stops[i], b = stops[Math.min(i + 1, stops.length - 1)];
  const c = a.map((ch, k) => Math.round(ch + (b[k] - ch) * f));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}
