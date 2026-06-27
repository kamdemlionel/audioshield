# AudioShield

**Forensic detection of AI-generated / deepfake audio.** A full-stack platform:
React + TypeScript frontend, FastAPI backend, a PyTorch CNN + Transformer ensemble,
PostgreSQL, Redis/Celery, and Docker orchestration behind an Nginx reverse proxy.

---

## ⚠️ Read this first — accuracy & demo mode

This repository ships a **complete, runnable platform** and a **correct, trainable
model architecture** — but **not a pre-trained detector**. With no weight files
present, the inference engine runs in **DEMO MODE**:

- It still produces a full structured result (verdict, probabilities, forensic
  metrics, waveform, spectrogram, segments) so the product is explorable end to end.
- Every demo verdict is flagged `demo_mode: true` and the explanation is prefixed
  `[DEMO MODE — not a validated result]`. The UI shows a prominent warning banner.

The architecture **targets ≥95% accuracy / ≤0.05 EER on ASVspoof**, but those
numbers are only meaningful **after you train on the real dataset**. The platform
deliberately never presents a verdict it can't stand behind. See
[`ml/README.md`](ml/README.md) to obtain the data and train real weights.

---

## Quick start (Docker)

```bash
cp .env.example .env          # then edit SECRET_KEY at minimum
docker compose up --build
```

- App (via Nginx reverse proxy): <http://localhost:8080>
- Interactive API docs (Swagger): <http://localhost:8080/api/docs>
- A default admin is seeded on first boot: **admin@audioshield.com / ChangeMe123!**
  (change this immediately).

## Local development (no Docker)

Backend:
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload      # defaults to a local SQLite DB
```

Frontend:
```bash
cd frontend
npm install
npm run dev                        # http://localhost:5173, proxies /api -> :8000
```

---

## Architecture

```
            ┌─────────── Nginx (reverse proxy, :8080) ───────────┐
            │   /            → frontend (React SPA)               │
            │   /api, /api/docs → backend (FastAPI)               │
            └────────────────────────────────────────────────────┘
                     │                         │
            ┌────────▼────────┐       ┌────────▼─────────┐
            │  React + TS     │       │   FastAPI        │
            │  Tailwind       │       │   SQLAlchemy     │──► PostgreSQL
            │  Framer Motion  │       │   JWT / API keys │
            │  Recharts       │       │   Inference engine│
            └─────────────────┘       │   (PyTorch)      │
                                      └────────┬─────────┘
                                               │  heavy batches
                                      ┌────────▼─────────┐
                                      │ Celery worker    │──► Redis
                                      └──────────────────┘
```

### Detection pipeline
1. Decode → resample (16 kHz) → peak-normalize (librosa).
2. Extract **MFCC** + **log-mel spectrogram** + five forensic descriptors
   (spectral consistency, voice modulation, temporal irregularity, prosody
   naturalness, noise-artifact score).
3. Run the **CNN** and **Transformer** classifiers; average their calibrated
   probabilities (**ensemble**).
4. Derive verdict / confidence, scan for **suspicious segments**, render
   waveform + spectrogram previews, and persist everything.
5. Generate a signed **PDF forensic report** on demand.

---

## Project structure

```
audioshield/
├── docker-compose.yml        # full stack
├── .env.example
├── nginx/nginx.conf          # root reverse proxy
├── weights/                  # drop trained {cnn,transformer}.pt here
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py           # FastAPI app, startup, health
│       ├── config.py · database.py · models.py · schemas.py
│       ├── security.py · deps.py · worker.py (Celery)
│       ├── routers/          # auth · analyze · history · report · admin
│       ├── services/         # analysis orchestration · PDF report
│       └── ml/               # features · architectures · inference · train
├── frontend/
│   ├── Dockerfile · nginx.conf
│   └── src/
│       ├── pages/            # Landing, Auth, Dashboard, Analyze, Results, History, ApiDocs, Admin
│       ├── components/ · context/ · lib/
└── ml/
    └── README.md             # dataset + training guide
```

---

## API summary

| Method | Endpoint | Description |
|-------:|----------|-------------|
| POST | `/api/auth/register` · `/login` | JWT auth |
| GET  | `/api/auth/me` | Current user |
| POST · GET · DELETE | `/api/auth/keys` | API-key management |
| POST | `/api/analyze` · `/analyze/batch` | Analyze audio |
| GET  | `/api/history` | List / search / filter scans |
| GET · DELETE · POST | `/api/history/{id}` · `…/reanalyze` | Scan detail / delete / re-run |
| GET  | `/api/report/{id}` | Download PDF report |
| GET  | `/api/models` | Model metadata + trained status |
| GET  | `/api/admin/stats` · `/admin/users` | Admin (RBAC-protected) |

Authenticate with `Authorization: Bearer <jwt>` **or** `X-API-Key: as_…`.

---

## Security

JWT auth · bcrypt password hashing · scoped API keys (only a hash is stored) ·
per-client rate limiting · file-type/size/duration validation · CORS · ORM
(parameterized queries) · HTTPS-ready behind the proxy. Change `SECRET_KEY` and
the seeded admin password before deploying.

## Tech stack

**Frontend:** React, TypeScript, Tailwind, Framer Motion, Recharts, React Router,
Axios, React Dropzone, Wavesurfer.js, Lucide.
**Backend:** FastAPI, Pydantic, SQLAlchemy, PostgreSQL, Celery, Redis, JWT.
**ML:** PyTorch, Librosa, NumPy, scikit-learn.
**Infra:** Docker, Docker Compose, Nginx.

## License

Provided as a starter/foundation. Review and harden before any production use.
Deepfake detection is probabilistic — corroborate high-stakes decisions with
additional evidence.
