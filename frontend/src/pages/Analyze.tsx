import { useCallback, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useDropzone } from "react-dropzone";
import { motion } from "framer-motion";
import { UploadCloud, FileAudio, Cpu, Waves, BarChart3, CheckCircle2 } from "lucide-react";
import Layout from "../components/Layout";
import { ScanAPI } from "../lib/api";

const PIPELINE = [
  { icon: FileAudio, label: "Decoding & normalizing" },
  { icon: Waves, label: "Extracting MFCC + mel spectrogram" },
  { icon: Cpu, label: "Running CNN + Transformer ensemble" },
  { icon: BarChart3, label: "Computing forensic metrics" },
];

export default function Analyze() {
  const nav = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState(-1);
  const [error, setError] = useState("");

  const onDrop = useCallback((accepted: File[]) => {
    if (accepted[0]) { setFile(accepted[0]); setError(""); }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "audio/*": [".wav", ".mp3", ".flac", ".ogg"] },
    maxFiles: 1,
  });

  const run = async () => {
    if (!file) return;
    setError(""); setProgress(0); setStage(0);
    // Animate the pipeline stages while the request is in flight.
    let s = 0;
    const timer = setInterval(() => { s = Math.min(s + 1, PIPELINE.length - 1); setStage(s); }, 700);
    try {
      const scan = await ScanAPI.analyze(file, setProgress);
      clearInterval(timer);
      setStage(PIPELINE.length);
      setTimeout(() => nav(`/results/${scan.id}`), 500);
    } catch (e: any) {
      clearInterval(timer);
      setStage(-1);
      setError(e?.response?.data?.detail ?? "Analysis failed");
    }
  };

  const scanning = stage >= 0 && stage < PIPELINE.length;

  return (
    <Layout scanning={scanning}>
      <h1 className="font-display text-3xl font-bold mb-2">Analyze audio</h1>
      <p className="text-slate-400 mb-8">Upload a clip to scan for synthetic speech and manipulation artifacts.</p>

      {stage < 0 ? (
        <>
          <div
            {...getRootProps()}
            className={`glass glass-hover cursor-pointer p-14 text-center border-dashed ${
              isDragActive ? "border-cyber-400 bg-cyber-500/5" : ""
            }`}
          >
            <input {...getInputProps()} />
            <UploadCloud className="mx-auto text-cyber-400" size={46} />
            <p className="mt-4 font-medium">{isDragActive ? "Drop it here" : "Drag & drop an audio file, or click to browse"}</p>
            <p className="text-sm text-slate-500 mt-1 mono">WAV · MP3 · FLAC · OGG</p>
          </div>

          {file && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="glass mt-6 p-5 flex items-center justify-between">
              <div className="flex items-center gap-3 min-w-0">
                <FileAudio className="text-cyber-300 shrink-0" />
                <div className="min-w-0">
                  <div className="truncate font-medium">{file.name}</div>
                  <div className="text-xs text-slate-500 mono">{(file.size / 1024).toFixed(1)} KB</div>
                </div>
              </div>
              <button onClick={run} className="btn-primary">Start scan</button>
            </motion.div>
          )}
          {error && <p className="text-signal-fake mt-4 text-sm">{error}</p>}
        </>
      ) : (
        <div className="glass p-10 max-w-2xl mx-auto">
          <div className="flex items-end justify-center gap-1.5 h-24 mb-8">
            {Array.from({ length: 40 }).map((_, i) => (
              <div key={i} className="animate-bar w-1.5 rounded-full bg-gradient-to-t from-cyber-600 to-cyber-400"
                   style={{ height: "100%", animationDelay: `${(i % 12) * 0.08}s` }} />
            ))}
          </div>
          <div className="space-y-3">
            {PIPELINE.map((p, i) => {
              const done = stage > i || stage >= PIPELINE.length;
              const active = stage === i;
              return (
                <div key={i} className={`flex items-center gap-3 p-3 rounded-lg transition ${active ? "bg-cyber-500/10" : ""}`}>
                  {done ? <CheckCircle2 className="text-signal-real" size={20} />
                        : <p.icon className={active ? "text-cyber-300 animate-pulse" : "text-slate-600"} size={20} />}
                  <span className={done ? "text-slate-300" : active ? "text-cyber-200" : "text-slate-600"}>{p.label}</span>
                </div>
              );
            })}
          </div>
          {progress > 0 && progress < 100 && (
            <div className="mt-6">
              <div className="h-1.5 bg-cyber-500/10 rounded-full overflow-hidden">
                <div className="h-full bg-cyber-400 transition-all" style={{ width: `${progress}%` }} />
              </div>
              <p className="text-xs text-slate-500 mt-1 mono">uploading… {progress}%</p>
            </div>
          )}
        </div>
      )}
    </Layout>
  );
}
