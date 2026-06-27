# AudioShield — Developer Documentation

## Table of Contents

1. [Getting Started](#1-getting-started)
2. [Project Structure](#2-project-structure)
3. [Environment Variables](#3-environment-variables)
4. [Running the Stack](#4-running-the-stack)
5. [Backend API Reference](#5-backend-api-reference)
6. [Authentication](#6-authentication)
7. [ML Model Training](#7-ml-model-training)
8. [Frontend Development](#8-frontend-development)
9. [Database](#9-database)
10. [PDF Reports](#10-pdf-reports)
11. [Admin Panel](#11-admin-panel)
12. [Security Hardening Checklist](#12-security-hardening-checklist)

---

## 1. Getting Started

### Prerequisites

- Docker ≥ 24 and Docker Compose v2
- (Optional, for local dev) Python 3.11+, Node.js 18+

### Quick start (Docker)

```bash
# Clone / download the project
cd audioshield

# The .env file is already present with a generated SECRET_KEY.
# Review it and change values as needed before proceeding.

docker compose up --build
```

The stack will be available at:

| URL | Service |
|---|---|
| http://localhost:8080 | Full application (via Nginx) |
| http://localhost:8080/api/docs | Interactive Swagger UI |
| http://localhost:8080/api/openapi.json | OpenAPI schema |

**Default admin account (change immediately):**  
Email: `admin@audioshield.com`  
Password: `ChangeMe123!`

---

## 2. Project Structure

```
audioshield/
├── .env                        # Active environment config (edit this)
├── .env.example                # Template with all available variables
├── docker-compose.yml          # Full 5-service stack
├── nginx/
│   └── nginx.conf              # Reverse proxy — routes / and /api
├── weights/                    # Drop cnn.pt and transformer.pt here
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # FastAPI app factory + startup hook
│       ├── config.py           # Pydantic settings (reads .env)
│       ├── database.py         # SQLAlchemy engine + session
│       ├── models.py           # ORM table definitions
│       ├── schemas.py          # Pydantic request/response schemas
│       ├── security.py         # bcrypt, JWT, API-key utilities
│       ├── deps.py             # FastAPI dependency injection
│       ├── worker.py           # Celery app definition
│       ├── routers/
│       │   ├── auth.py         # /api/auth/*
│       │   ├── analyze.py      # /api/analyze/*
│       │   ├── history.py      # /api/history/*
│       │   ├── report.py       # /api/report/*
│       │   └── admin.py        # /api/admin/*
│       ├── services/
│       │   ├── analysis.py     # Upload validation + inference orchestration
│       │   └── report.py       # PDF generation (ReportLab)
│       └── ml/
│           ├── features.py     # Audio loading + feature extraction
│           ├── architectures.py # SpoofCNN, SpoofTransformer, Ensemble
│           ├── inference.py    # InferenceEngine singleton
│           └── train.py        # Training script
├── frontend/
│   ├── Dockerfile
│   ├── .env                    # VITE_API_BASE=/api
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx             # Router setup
│       ├── main.tsx
│       ├── lib/api.ts          # Axios instance + interceptors
│       ├── context/
│       │   └── AuthContext.tsx # JWT state + login/logout
│       ├── components/         # Layout, Background, ConfidenceRing, common
│       └── pages/              # Landing, Auth, Dashboard, Analyze, Results,
│                               # History, ApiDocs, Admin
└── ml/
    └── README.md               # Dataset download + training guide
```

---

## 3. Environment Variables

All variables are read from the root `.env` file by the backend via `pydantic-settings`. Docker Compose injects service-specific overrides (e.g., `DATABASE_URL`) directly.

### Core

| Variable | Default | Description |
|---|---|---|
| `ENVIRONMENT` | `development` | `development` or `production` |
| `SECRET_KEY` | *(generated)* | JWT signing key — **must be changed in production** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | JWT lifetime in minutes |

### Database

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql://audioshield:audioshield@db:5432/audioshield` | SQLAlchemy DSN — Docker overrides this automatically. Use `sqlite:///./audioshield.db` for local dev without Docker. |

### Redis / Celery

| Variable | Default | Description |
|---|---|---|
| `REDIS_URL` | `redis://redis:6379/0` | Main Redis connection |
| `CELERY_BROKER_URL` | `redis://redis:6379/1` | Celery task broker |
| `CELERY_RESULT_BACKEND` | `redis://redis:6379/2` | Celery result storage |

### Uploads & ML

| Variable | Default | Description |
|---|---|---|
| `UPLOAD_DIR` | `/app/uploads` | Directory where audio files are stored |
| `MAX_UPLOAD_MB` | `25` | Maximum upload size in megabytes |
| `MODEL_WEIGHTS_PATH` | `/app/weights` | Directory containing `cnn.pt` and `transformer.pt` |
| `SAMPLE_RATE` | `16000` | Audio resampling target (Hz) |
| `N_MFCC` | `40` | Number of MFCC coefficients |
| `N_MELS` | `128` | Number of mel filter bank bins |

### Rate Limiting

| Variable | Default | Description |
|---|---|---|
| `RATE_LIMIT_PER_MINUTE` | `60` | Max API requests per client per minute |

---

## 4. Running the Stack

### Docker (recommended)

```bash
# Build and start all services
docker compose up --build

# Run in background
docker compose up --build -d

# View logs
docker compose logs -f backend
docker compose logs -f worker

# Stop everything
docker compose down

# Stop and remove volumes (wipes database and uploads)
docker compose down -v
```

### Local backend (no Docker)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Needs a local Redis for Celery (or skip Celery — sync analysis still works)
uvicorn app.main:app --reload
# API: http://localhost:8000
# Docs: http://localhost:8000/api/docs
```

Falls back to SQLite automatically when `DATABASE_URL` is not set.

### Local frontend (no Docker)

```bash
cd frontend
npm install
npm run dev
# http://localhost:5173  (proxies /api → http://localhost:8000)
```

---

## 5. Backend API Reference

Interactive docs are available at `/api/docs` (Swagger UI) once the stack is running.

### Authentication endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | None | Create account, returns JWT |
| POST | `/api/auth/login` | None | Login with email/password, returns JWT |
| POST | `/api/auth/token` | None | OAuth2 password flow (for Swagger UI) |
| GET | `/api/auth/me` | Required | Return current user info |
| GET | `/api/auth/keys` | Required | List API keys |
| POST | `/api/auth/keys` | Required | Create API key |
| DELETE | `/api/auth/keys/{id}` | Required | Revoke API key |

### Analysis endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/api/analyze` | Required | Upload and analyze one audio file (sync) |
| POST | `/api/analyze/batch` | Required | Upload and analyze multiple files |

**Request (single):** `multipart/form-data`, field `file`.  
**Accepted formats:** `.wav`, `.mp3`, `.flac`, `.ogg`  
**Limits:** max 25 MB, 0.4 s – 600 s duration.

**Response:**
```json
{
  "id": "uuid",
  "status": "completed",
  "verdict": "fake | real | uncertain",
  "confidence": 0.84,
  "fake_probability": 0.92,
  "demo_mode": true,
  "processing_ms": 312,
  "file_name": "sample.wav",
  "duration_seconds": 4.2,
  "analysis": {
    "forensic_metrics": { ... },
    "model_scores": [ ... ],
    "suspicious_segments": [ ... ],
    "waveform": [ ... ],
    "spectrogram": [ ... ],
    "explanation": "..."
  }
}
```

### History endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/history` | Required | List scans (paginated, filterable) |
| GET | `/api/history/{id}` | Required | Single scan detail |
| DELETE | `/api/history/{id}` | Required | Delete scan |
| POST | `/api/history/{id}/reanalyze` | Required | Re-run inference on same file |

### Report endpoint

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/report/{scan_id}` | Required | Download PDF forensic report |

The PDF is generated on first request and cached for subsequent downloads.

### System endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/api/health` | None | Health check + model status |
| GET | `/api/models` | None | Model metadata and trained/demo status |

### Admin endpoints (admin role required)

| Method | Path | Description |
|---|---|---|
| GET | `/api/admin/stats` | Platform-wide usage statistics |
| GET | `/api/admin/users` | List all users |

---

## 6. Authentication

### JWT (recommended for web clients)

```bash
# Login
curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "yourpassword"}'

# Use the token
curl http://localhost:8080/api/history \
  -H "Authorization: Bearer <token>"
```

Tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 24 h). Re-login to refresh.

### API Key (recommended for programmatic / server-side use)

```bash
# Create a key (requires a valid JWT first)
curl -X POST http://localhost:8080/api/auth/keys \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "my-script"}'
# Response includes "key": "as_..." — save this, it is shown only once.

# Use the key
curl http://localhost:8080/api/analyze \
  -H "X-API-Key: as_..." \
  -F "file=@audio.wav"
```

---

## 7. ML Model Training

The included architecture targets ≥ 95% accuracy / ≤ 0.05 EER on ASVspoof 2019 LA. To enable real detection:

1. Download the ASVspoof 2019 LA dataset (see `ml/README.md` for the exact URL and license).
2. Run the training script:
   ```bash
   cd backend
   source .venv/bin/activate
   python -m app.ml.train \
     --data_dir /path/to/ASVspoof2019_LA \
     --output_dir ./weights \
     --epochs 50
   ```
3. Copy `weights/cnn.pt` and `weights/transformer.pt` into the project `weights/` directory.
4. Restart the backend — it will detect the files and switch out of demo mode:
   ```bash
   docker compose restart backend worker
   ```

Verify with:
```bash
curl http://localhost:8080/api/health | python3 -m json.tool
# "demo_mode" should be false
```

---

## 8. Frontend Development

### Available scripts

```bash
cd frontend
npm run dev        # Dev server with HMR at http://localhost:5173
npm run build      # Production build → dist/
npm run preview    # Preview production build locally
npm run lint       # ESLint
```

### API client (`src/lib/api.ts`)

All requests go through a single Axios instance. The JWT is injected by a request interceptor from `AuthContext`. To add a new endpoint:

```typescript
import api from '../lib/api';

// GET
const { data } = await api.get('/history');

// POST with file
const form = new FormData();
form.append('file', file);
const { data } = await api.post('/analyze', form);
```

### Adding a page

1. Create `src/pages/MyPage.tsx`
2. Add a route in `src/App.tsx`
3. Add a nav link in `src/components/Layout.tsx` if needed

### Environment

The only frontend env var is `VITE_API_BASE` in `frontend/.env`. It defaults to `/api` (routed through Nginx). For standalone dev (no Docker), set it to `http://localhost:8000/api`.

---

## 9. Database

AudioShield uses **PostgreSQL 16** in Docker and falls back to **SQLite** for local dev.

### Schema migrations

The schema is created automatically on startup via `init_db()` in `backend/app/database.py` (SQLAlchemy `create_all`). There is no migration framework (Alembic) in the current version — schema changes require manual `ALTER TABLE` or a full `down -v && up`.

### Connecting manually

```bash
docker compose exec db psql -U audioshield -d audioshield
```

Useful queries:
```sql
-- Recent scans
SELECT id, verdict, confidence, demo_mode, created_at FROM scans ORDER BY created_at DESC LIMIT 20;

-- API key usage
SELECT name, prefix, request_count, last_used_at FROM api_keys;

-- Model inference log
SELECT model_name, AVG(latency_ms), AVG(fake_probability), COUNT(*) FROM model_logs GROUP BY model_name;
```

---

## 10. PDF Reports

Reports are generated on first `GET /api/report/{scan_id}` using **ReportLab** and cached at `UPLOAD_DIR/reports/{scan_id}.pdf`.

The report includes:
- Color-coded verdict banner
- Demo mode warning (when applicable)
- Audio file metadata
- Forensic metrics table
- Per-model score comparison
- Suspicious segments (if any)
- Technical explanation paragraph
- Disclaimer footer

To regenerate a report (e.g., after weight update), delete the cached PDF file and call the endpoint again.

---

## 11. Admin Panel

Access at http://localhost:8080/admin (must be logged in as admin).

**Default credentials:** `admin@audioshield.com` / `ChangeMe123!`

The admin panel shows:
- Platform-wide scan statistics
- User list with activity metrics

The admin account is seeded on first boot. To promote an existing user to admin, update the database directly:

```sql
UPDATE users SET is_admin = true WHERE email = 'user@example.com';
```

---

## 12. Security Hardening Checklist

Before any internet-facing deployment:

- [ ] Change `SECRET_KEY` in `.env` to a cryptographically random string (≥ 32 bytes)
- [ ] Change the default admin password (`ChangeMe123!`)
- [ ] Set `ENVIRONMENT=production` in `.env`
- [ ] Add TLS certificates to `nginx/nginx.conf` and redirect HTTP → HTTPS
- [ ] Restrict `cors_origins` in `backend/app/config.py` to your actual domain
- [ ] Change the PostgreSQL credentials in `docker-compose.yml` and `.env`
- [ ] Consider using Docker secrets or a secrets manager instead of a plain `.env` file
- [ ] Review `RATE_LIMIT_PER_MINUTE` for your expected traffic
- [ ] Set up log aggregation and alerting (the backend logs to stdout at INFO level)
- [ ] Add email verification to the registration flow
- [ ] Back up the `pgdata` Docker volume regularly
