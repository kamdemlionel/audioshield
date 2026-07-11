import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ShieldCheck, Waves, Cpu, FileSearch, Gauge, Lock, ChevronRight, Sun, Moon } from "lucide-react";
import { useState } from "react";
import Background from "../components/Background";
import { useTheme } from "../context/ThemeContext";

const features = [
  { icon: Waves, title: "Waveform & spectral forensics", body: "MFCC, mel-spectrogram and spectral-consistency analysis surface artifacts invisible to the ear." },
  { icon: Cpu, title: "CNN + Transformer ensemble", body: "Two complementary architectures vote on every clip, trained on ASVspoof 2019 & 2021 protocols." },
  { icon: FileSearch, title: "Segment-level timeline", body: "Pinpoint the exact seconds where synthesis artifacts appear, not just a single global score." },
  { icon: Gauge, title: "Confidence you can read", body: "Calibrated probability meters and per-model breakdowns, exportable as a signed PDF report." },
  { icon: Lock, title: "Built for teams", body: "JWT auth, scoped API keys, rate limiting and an admin console for monitoring detection at scale." },
  { icon: ShieldCheck, title: "Honest by design", body: "Untrained deployments are clearly flagged. We never present a verdict we can't stand behind." },
];

const faqs = [
  ["What audio formats are supported?", "WAV, MP3, FLAC and OGG, up to the configured size and duration limits."],
  ["How accurate is detection?", "Accuracy depends entirely on the trained weights you supply. The architecture targets ≥95% accuracy / ≤0.05 EER on ASVspoof; out of the box the platform runs in clearly-labelled demo mode."],
  ["Can I use it programmatically?", "Yes — every capability is exposed via a REST API with API-key authentication. See the API docs page."],
  ["Is my audio stored?", "Uploaded files and results are stored against your account so you can review history and re-analyze. You can delete any scan at any time."],
];

const stats = [
  { k: "2", v: "neural architectures" },
  { k: "5", v: "forensic metrics" },
  { k: "REST", v: "developer API" },
  { k: "PDF", v: "signed reports" },
];

export default function Landing() {
  const [open, setOpen] = useState<number | null>(0);
  const { theme, toggleTheme } = useTheme();
  return (
    <div className="relative min-h-screen">
      <Background />
      {/* Nav */}
      <header className="relative z-20 mx-auto max-w-7xl px-4 h-16 flex items-center justify-between">
        <div className="flex items-center gap-2 font-display font-semibold text-lg">
          <ShieldCheck className="text-cyber-400" /> <span className="text-gradient">AudioShield</span>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={toggleTheme}
            aria-label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            className="btn-ghost grid place-items-center !p-2.5"
          >
            {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <Link to="/login" className="btn-ghost !py-2 !px-4 text-sm">Login</Link>
          <Link to="/register" className="btn-primary !py-2 !px-4 text-sm">Get started</Link>
        </div>
      </header>

      {/* Hero */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 pt-16 pb-24 text-center">
        <motion.div initial={{ opacity: 0, y: 24 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}>
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs uppercase tracking-widest text-cyber-300 border border-cyber-500/30 mono">
            <span className="w-2 h-2 rounded-full bg-cyber-400 animate-pulse" /> forensic audio intelligence
          </span>
          <h1 className="font-display text-5xl md:text-6xl font-bold mt-6 leading-tight">
            Detect <span className="text-gradient">AI-generated audio</span><br /> and fake news instantly
          </h1>
          <p className="max-w-2xl mx-auto mt-6 text-lg text-slate-300">
            AudioShield uses deep learning and forensic audio analysis to identify synthetic speech,
            deepfake voices and manipulated content — with transparent, explainable results.
          </p>
          <div className="flex items-center justify-center gap-4 mt-8">
            <Link to="/register" className="btn-primary flex items-center gap-2">Start analysis <ChevronRight size={18} /></Link>
            <a href="#features" className="btn-ghost">View demo</a>
          </div>
        </motion.div>

        {/* Equalizer visualization */}
        <motion.div
          initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.3 }}
          className="glass mt-16 mx-auto max-w-3xl p-8"
        >
          <div className="flex items-end justify-center gap-1.5 h-40">
            {Array.from({ length: 64 }).map((_, i) => (
              <div
                key={i}
                className="animate-bar w-2 rounded-full bg-gradient-to-t from-cyber-600 to-cyber-400"
                style={{ height: "100%", animationDelay: `${(i % 16) * 0.07}s` }}
              />
            ))}
          </div>
          <p className="text-slate-400 text-sm mt-4 mono">live spectral analysis · scanning for synthesis artifacts</p>
        </motion.div>
      </section>

      {/* Stats */}
      <section className="relative z-10 mx-auto max-w-7xl px-4 grid grid-cols-2 md:grid-cols-4 gap-4 -mt-8">
        {stats.map((s) => (
          <div key={s.v} className="glass p-6 text-center">
            <div className="font-display text-3xl font-bold text-cyber-300">{s.k}</div>
            <div className="text-sm text-slate-400 mt-1">{s.v}</div>
          </div>
        ))}
      </section>

      {/* Features */}
      <section id="features" className="relative z-10 mx-auto max-w-7xl px-4 py-24">
        <h2 className="font-display text-3xl font-bold text-center">Built like a forensic instrument</h2>
        <div className="grid md:grid-cols-3 gap-5 mt-12">
          {features.map((f) => (
            <div key={f.title} className="glass glass-hover p-6">
              <f.icon className="text-cyber-400" />
              <h3 className="font-display font-semibold text-lg mt-4">{f.title}</h3>
              <p className="text-slate-400 text-sm mt-2">{f.body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* FAQ */}
      <section className="relative z-10 mx-auto max-w-3xl px-4 pb-24">
        <h2 className="font-display text-3xl font-bold text-center mb-10">Questions</h2>
        <div className="space-y-3">
          {faqs.map(([q, a], i) => (
            <div key={i} className="glass overflow-hidden">
              <button onClick={() => setOpen(open === i ? null : i)} className="w-full flex justify-between items-center p-5 text-left">
                <span className="font-medium">{q}</span>
                <ChevronRight className={`transition ${open === i ? "rotate-90 text-cyber-400" : "text-slate-500"}`} size={18} />
              </button>
              {open === i && <p className="px-5 pb-5 text-slate-400 text-sm">{a}</p>}
            </div>
          ))}
        </div>
      </section>

      <footer className="relative z-10 border-t border-cyber-500/10">
        <div className="mx-auto max-w-7xl px-4 py-8 text-sm text-slate-500 text-center">
          © {new Date().getFullYear()} AudioShield — forensic audio intelligence
        </div>
      </footer>
    </div>
  );
}
