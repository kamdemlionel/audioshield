import axios from "axios";

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

export const api = axios.create({ baseURL: API_BASE });

// Attach bearer token from localStorage on every request.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("as_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export interface ModelScore { model_name: string; fake_probability: number; latency_ms: number; }
export interface ForensicMetrics {
  spectral_consistency: number; voice_modulation: number; temporal_irregularity: number;
  prosody_naturalness: number; noise_artifact_score: number;
}
export interface SuspiciousSegment { start: number; end: number; fake_probability: number; reason: string; }
export interface AnalysisPayload {
  verdict: string; confidence: number; fake_probability: number; demo_mode: boolean;
  processing_ms: number; model_scores: ModelScore[]; forensic_metrics: ForensicMetrics;
  suspicious_segments: SuspiciousSegment[]; waveform: number[]; spectrogram: number[][]; explanation: string;
}
export interface Scan {
  id: string; status: string; verdict: string | null; confidence: number; fake_probability: number;
  processing_ms: number; demo_mode: boolean; created_at: string; file_name: string; duration_seconds: number;
  analysis?: AnalysisPayload | null;
}
export interface User { id: string; email: string; full_name: string; is_admin: boolean; created_at: string; }

export const AuthAPI = {
  register: (email: string, password: string, full_name: string) =>
    api.post("/auth/register", { email, password, full_name }).then((r) => r.data),
  login: (email: string, password: string) =>
    api.post("/auth/login", { email, password }).then((r) => r.data),
  me: () => api.get<User>("/auth/me").then((r) => r.data),
  listKeys: () => api.get("/auth/keys").then((r) => r.data),
  createKey: (name: string) => api.post("/auth/keys", { name }).then((r) => r.data),
  revokeKey: (id: string) => api.delete(`/auth/keys/${id}`),
};

export const ScanAPI = {
  analyze: (file: File, onProgress?: (p: number) => void) => {
    const fd = new FormData();
    fd.append("file", file);
    return api
      .post<Scan>("/analyze", fd, {
        onUploadProgress: (e) =>
          onProgress && e.total && onProgress(Math.round((e.loaded / e.total) * 100)),
      })
      .then((r) => r.data);
  },
  batch: (files: File[]) => {
    const fd = new FormData();
    files.forEach((f) => fd.append("files", f));
    return api.post<Scan[]>("/analyze/batch", fd).then((r) => r.data);
  },
  history: (params: { q?: string; verdict?: string; limit?: number; offset?: number }) =>
    api.get<{ total: number; items: Scan[] }>("/history", { params }).then((r) => r.data),
  get: (id: string) => api.get<Scan>(`/history/${id}`).then((r) => r.data),
  remove: (id: string) => api.delete(`/history/${id}`),
  reanalyze: (id: string) => api.post<Scan>(`/history/${id}/reanalyze`).then((r) => r.data),
  reportUrl: (id: string) => `${API_BASE}/report/${id}`,
  models: () => api.get("/models").then((r) => r.data),
};

export const AdminAPI = {
  stats: () => api.get("/admin/stats").then((r) => r.data),
  users: () => api.get("/admin/users").then((r) => r.data),
};
