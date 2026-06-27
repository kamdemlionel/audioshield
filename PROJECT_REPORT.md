# AudioShield — Project Report

**Date:** 2026-06-16  
**Version:** 0.1.0  
**Status:** Functional platform, running in DEMO MODE (no trained weights present)

---

## 1. Executive Summary

AudioShield is a full-stack forensic platform designed to detect AI-generated and deepfake audio. It accepts audio file uploads, runs a CNN + Transformer ML ensemble over the signal, and returns a structured verdict (real / fake / uncertain) along with confidence scores, forensic metrics, a waveform/spectrogram visualization, and a downloadable PDF report.

The platform ships complete and runnable but without pre-trained model weights. In this state it operates in **DEMO MODE**, producing deterministic but heuristic verdicts that are clearly flagged as non-validated. Real detection requires training the included architecture on the ASVspoof dataset (see `ml/README.md`).

---

## 2. Architecture Overview

```
Browser
  └── Nginx (:8080)
        ├── / ──────────────► React SPA (Frontend container)
        └── /api ────────────► FastAPI (Backend container)
                                    ├── PostgreSQL (db container)
                                    ├── Redis (redis container)
                                    └── Celery Worker (worker container)
```

### Services (Docker Compose)

| Service | Image / Build | Port | Role |
|---|---|---|---|
| `nginx` | nginx:1.27-alpine | **8080** (public) | Reverse proxy |
| `frontend` | ./frontend | 80 (internal) | React SPA served by Nginx |
| `backend` | ./backend | 8000 (internal) | FastAPI REST API + ML inference |
| `worker` | ./backend | — | Celery async task worker |
| `db` | postgres:16-alpine | 5432 (internal) | PostgreSQL database |
| `redis` | redis:7-alpine | 6379 (internal) | Celery broker + result backend |

---

## 3. Backend

**Framework:** FastAPI + SQLAlchemy + Pydantic  
**Entry point:** `backend/app/main.py`

### API Routers

| Router | Prefix | Description |
|---|---|---|
| `auth` | `/api/auth` | Register, login, JWT, API-key CRUD |
| `analyze` | `/api/analyze` | Single and batch audio analysis |
| `history` | `/api/history` | List, search, filter, delete, re-analyze scans |
| `report` | `/api/report` | Download PDF forensic reports |
| `admin` | `/api/admin` | Platform stats and user management (admin-only) |

### Authentication

Two methods are supported, both checked in `backend/app/deps.py`:

- **JWT Bearer token** — obtained via `/api/auth/login` or `/api/auth/register`, valid for 24 hours by default (`ACCESS_TOKEN_EXPIRE_MINUTES=1440`).
- **API Key** (`X-API-Key: as_...`) — scoped per user, only the SHA-256 hash is stored, full key shown once on creation.

Passwords are hashed with **bcrypt** (72-byte truncation applied). JWTs are signed with **HS256** using `SECRET_KEY`.

### Database Schema

| Table | Purpose |
|---|---|
| `users` | Accounts (id, email, full_name, hashed_password, is_admin) |
| `uploaded_files` | Audio file metadata (path, size, duration, SHA-256) |
| `scans` | One scan per upload (verdict, confidence, fake_probability, status) |
| `analysis_results` | Full forensic JSON payload for a scan (1:1 with scans) |
| `reports` | PDF report path per scan (1:1 with scans) |
| `api_keys` | Per-user API keys (prefix visible, full key never stored) |
| `model_logs` | Audit trail of every inference (latency, score, demo_mode flag) |

### Analysis Pipeline (`backend/app/services/analysis.py`)

1. **Validate & store** — check extension (`.wav`, `.mp3`, `.flac`, `.ogg`), enforce size limit (25 MB), write to `UPLOAD_DIR`.
2. **Load & decode** — librosa loads mono at 16 kHz and peak-normalizes.
3. **Duration check** — reject if < 0.4 s or > 600 s.
4. **Feature extraction** (`backend/app/ml/features.py`):
   - MFCC (40 coefficients)
   - Log-mel spectrogram (128 mel bins)
   - 5 forensic descriptors (see §5)
5. **Inference** (`backend/app/ml/inference.py`) — run CNN and Transformer, average probabilities.
6. **Persist** — write `Scan`, `AnalysisResult`, and `ModelLog` rows.
7. **Return** full structured result to the caller.

---

## 4. ML Models

**Location:** `backend/app/ml/`

### SpoofCNN (`architectures.py`)

A 2D convolutional network operating on the log-mel spectrogram `(B, 1, 128, 256)`:

```
4× Conv block (Conv2d → BatchNorm → ReLU → MaxPool2d)
channels: 1 → 32 → 64 → 128 → 128
AdaptiveAvgPool2d(1) → Flatten → Dropout(0.3) → Linear(128→64) → ReLU → Linear(64→1)
```

Output: single logit → `sigmoid` → P(fake).

### SpoofTransformer (`architectures.py`)

Treats spectrogram frames as a token sequence:

```
Linear(128 → 192)  # project mel bins to d_model
Prepend [CLS] token + positional embedding
4× TransformerEncoderLayer (d_model=192, nhead=4, ff=768, GELU, dropout=0.2)
LayerNorm → take CLS output → Linear(192→1)
```

Output: single logit → `sigmoid` → P(fake).

### Ensemble

Simple probability-level mean of CNN and Transformer scores. Verdict thresholds:

| P(fake) | Verdict |
|---|---|
| ≥ 0.60 | `fake` |
| ≤ 0.40 | `real` |
| 0.41 – 0.59 | `uncertain` |

Confidence = `|P(fake) − 0.5| × 2` (0 at the boundary, 1 at maximum certainty).

### Demo Mode

When `weights/cnn.pt` or `weights/transformer.pt` are absent, a heuristic score is derived from forensic descriptors:

```
score = 0.35 × noise_artifact_score
      + 0.30 × (1 − prosody_naturalness)
      + 0.20 × spectral_consistency
      + 0.15 × (1 − voice_modulation)
```

Every demo result is flagged `demo_mode: true` and carries a warning prefix in the explanation text.

---

## 5. Forensic Metrics

Five interpretable signal descriptors are computed for every scan:

| Metric | What it measures | Higher = |
|---|---|---|
| `spectral_consistency` | Frame-to-frame stability of spectral centroid | More uniform (can indicate synthesis) |
| `voice_modulation` | Pitch (F0) variability via YIN estimator | More natural pitch variation |
| `temporal_irregularity` | Short-term energy variability | More bursty / irregular |
| `prosody_naturalness` | Onset envelope autocorrelation strength | More rhythmically natural |
| `noise_artifact_score` | High-frequency energy ratio (> 40% Nyquist) | More high-band artifacts |

---

## 6. Frontend

**Stack:** React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, Wavesurfer.js, React Dropzone, Axios, Lucide icons.

### Pages

| Page | Route | Description |
|---|---|---|
| Landing | `/` | Marketing / feature overview |
| Auth | `/auth` | Login and registration |
| Dashboard | `/dashboard` | Overview of recent scans and stats |
| Analyze | `/analyze` | Drag-and-drop audio upload, single / batch |
| Results | `/results/:id` | Full scan result with waveform, spectrogram, metrics |
| History | `/history` | Paginated scan history with search/filter |
| API Docs | `/api-docs` | Interactive endpoint reference |
| Admin | `/admin` | User management and platform stats (admin only) |

### Auth Context (`frontend/src/context/AuthContext.tsx`)

Stores the JWT in memory (not `localStorage`) and injects it via Axios interceptors defined in `frontend/src/lib/api.ts`.

---

## 7. PDF Report

Generated on demand (`GET /api/report/:id`) by `backend/app/services/report.py` using **ReportLab**. Contains:

- Verdict banner (color-coded: red/green/amber)
- Demo mode warning (when applicable)
- Audio metadata (filename, duration, sample rate, size, SHA-256)
- Forensic metrics table
- Per-model score comparison table
- Suspicious segments table
- Full explanation paragraph

---

## 8. Security

| Control | Implementation |
|---|---|
| Password hashing | bcrypt (work factor from `bcrypt.gensalt()`) |
| JWT signing | HS256 with `SECRET_KEY` |
| API key storage | Only SHA-256 hash stored; prefix shown for identification |
| Rate limiting | Per-client 60 req/min via `deps.py` |
| File validation | Extension allowlist + size cap + duration bounds |
| SQL injection | SQLAlchemy ORM (parameterized queries only) |
| CORS | Configurable origins list in `config.py` |
| HTTPS | Ready behind Nginx proxy; add TLS certificates to `nginx/nginx.conf` |

---

## 9. Configuration Reference

All configuration lives in `.env` (root) and is loaded by `backend/app/config.py` via `pydantic-settings`.

| Variable | Default | Notes |
|---|---|---|
| `SECRET_KEY` | *(set in .env)* | **Change before any deployment** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | JWT lifetime (1 day) |
| `DATABASE_URL` | PostgreSQL via Docker | Override for external DB |
| `REDIS_URL` | `redis://redis:6379/0` | Override for external Redis |
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | Celery task broker |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/2` | Celery result storage |
| `UPLOAD_DIR` | `/app/uploads` | Audio file storage path |
| `MAX_UPLOAD_MB` | `25` | Per-file size limit |
| `MODEL_WEIGHTS_PATH` | `/app/weights` | Drop `cnn.pt` + `transformer.pt` here |
| `SAMPLE_RATE` | `16000` | Target audio sample rate (Hz) |
| `N_MFCC` | `40` | MFCC coefficient count |
| `N_MELS` | `128` | Mel filter bank size |
| `RATE_LIMIT_PER_MINUTE` | `60` | Requests per client per minute |

Local dev without Docker falls back to **SQLite** (`audioshield.db`) automatically.

---

## 10. Known Limitations & Next Steps

1. **No trained weights** — must train on ASVspoof (or equivalent) to get validated accuracy.
2. **Synchronous inference** — the `/api/analyze` endpoint blocks the request. For large files or high concurrency, route through the Celery worker (`/api/analyze/batch` already exists; a fully async flow requires a polling/webhook mechanism).
3. **No TLS** — Nginx config ships without HTTPS. Add certificates before any internet-facing deployment.
4. **Default admin credentials** — change `admin@audioshield.com / ChangeMe123!` immediately on first boot.
5. **Single-host Docker Compose** — not production-grade; consider Kubernetes or a managed container service for scale.
6. **No email verification** — registration accepts any email without confirmation.
