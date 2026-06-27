import { useEffect, useState } from "react";
import { KeyRound, Copy, Trash2, Plus, Check } from "lucide-react";
import Layout from "../components/Layout";
import { AuthAPI } from "../lib/api";

const endpoints = [
  { m: "POST", p: "/api/auth/register", d: "Create an account, returns a JWT." },
  { m: "POST", p: "/api/auth/login", d: "Authenticate, returns a JWT." },
  { m: "POST", p: "/api/analyze", d: "Analyze one audio file (multipart 'file')." },
  { m: "POST", p: "/api/analyze/batch", d: "Analyze multiple files ('files')." },
  { m: "GET", p: "/api/history", d: "List scans. Query: q, verdict, limit, offset." },
  { m: "GET", p: "/api/history/{id}", d: "Full scan detail incl. forensic payload." },
  { m: "GET", p: "/api/report/{id}", d: "Download the PDF forensic report." },
  { m: "GET", p: "/api/models", d: "List models and whether they are trained." },
];

const curl = `curl -X POST https://your-host/api/analyze \\
  -H "X-API-Key: as_your_key_here" \\
  -F "file=@sample.wav"`;

export default function ApiDocs() {
  const [keys, setKeys] = useState<any[]>([]);
  const [newKey, setNewKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const load = () => AuthAPI.listKeys().then(setKeys).catch(() => {});
  useEffect(() => { load(); }, []);

  const create = async () => { const k = await AuthAPI.createKey("api-key"); setNewKey(k.key); load(); };
  const revoke = async (id: string) => { await AuthAPI.revokeKey(id); load(); };
  const copy = (t: string) => { navigator.clipboard.writeText(t); setCopied(true); setTimeout(() => setCopied(false), 1500); };

  return (
    <Layout>
      <h1 className="font-display text-3xl font-bold mb-2">Developer API</h1>
      <p className="text-slate-400 mb-8">Authenticate with a bearer JWT or an <span className="mono">X-API-Key</span> header.</p>

      {/* API keys */}
      <div className="glass p-6 mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="font-display text-xl font-semibold flex items-center gap-2"><KeyRound className="text-cyber-400" size={20} /> API keys</h2>
          <button onClick={create} className="btn-primary flex items-center gap-2 text-sm"><Plus size={15} /> New key</button>
        </div>
        {newKey && (
          <div className="border border-signal-warn/40 bg-amber-500/5 rounded-lg p-4 mb-4">
            <p className="text-sm text-signal-warn mb-2">Copy this key now — it is shown only once.</p>
            <div className="flex items-center gap-2">
              <code className="mono text-sm bg-ink/60 px-3 py-2 rounded flex-1 truncate">{newKey}</code>
              <button onClick={() => copy(newKey)} className="btn-ghost !py-2 !px-3 flex items-center gap-1 text-sm">
                {copied ? <Check size={15} /> : <Copy size={15} />}
              </button>
            </div>
          </div>
        )}
        {keys.length === 0 ? (
          <p className="text-slate-400 text-sm">No keys yet.</p>
        ) : (
          <div className="divide-y divide-cyber-500/10">
            {keys.map((k) => (
              <div key={k.id} className="flex items-center justify-between py-3">
                <div>
                  <span className="mono text-sm">{k.prefix}••••••</span>
                  <span className="text-xs text-slate-500 ml-3">{k.request_count} requests</span>
                </div>
                <button onClick={() => revoke(k.id)} className="p-2 rounded-lg hover:bg-red-500/10 text-slate-400 hover:text-signal-fake"><Trash2 size={16} /></button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Quickstart */}
      <div className="glass p-6 mb-6">
        <h2 className="font-display text-xl font-semibold mb-3">Quickstart</h2>
        <pre className="mono text-sm bg-ink/70 rounded-lg p-4 overflow-x-auto text-cyber-200">{curl}</pre>
      </div>

      {/* Endpoints */}
      <div className="glass p-6">
        <h2 className="font-display text-xl font-semibold mb-4">Endpoints</h2>
        <div className="divide-y divide-cyber-500/10">
          {endpoints.map((e) => (
            <div key={e.p} className="flex items-center gap-4 py-3">
              <span className={`mono text-xs font-bold px-2 py-1 rounded ${e.m === "GET" ? "text-cyber-300 bg-cyber-500/15" : "text-emerald-300 bg-emerald-500/15"}`}>{e.m}</span>
              <code className="mono text-sm text-slate-200">{e.p}</code>
              <span className="text-sm text-slate-400 ml-auto hidden md:block">{e.d}</span>
            </div>
          ))}
        </div>
        <p className="text-sm text-slate-500 mt-4">Full interactive reference at <code className="mono">/api/docs</code> (Swagger UI).</p>
      </div>
    </Layout>
  );
}
