"""AudioShield API entrypoint."""
import logging

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .database import SessionLocal, init_db
from .deps import get_current_user
from .ml.inference import get_engine
from .models import User
from .routers import admin, analyze, auth, history, report
from .schemas import HealthResponse, ModelInfo
from .security import hash_password

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
log = logging.getLogger("audioshield")

app = FastAPI(
    title="AudioShield API",
    version="0.1.0",
    description="Deepfake / AI-generated audio detection platform. "
                "NOTE: ships in DEMO MODE until trained model weights are provided.",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api = settings.api_v1_prefix
app.include_router(auth.router, prefix=api)
app.include_router(analyze.router, prefix=api)
app.include_router(history.router, prefix=api)
app.include_router(report.router, prefix=api)
app.include_router(admin.router, prefix=api)


@app.on_event("startup")
def on_startup():
    init_db()
    get_engine()  # warm the models once
    _seed_admin()
    log.info("AudioShield started — demo_mode=%s", get_engine().demo_mode)


def _seed_admin():
    """Create a default admin on first boot so the admin dashboard is reachable."""
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.email == "admin@audioshield.com").first():
            db.add(User(
                email="admin@audioshield.com",
                full_name="AudioShield Admin",
                hashed_password=hash_password("ChangeMe123!"),
                is_admin=True,
            ))
            db.commit()
            log.info("Seeded default admin: admin@audioshield.com / ChangeMe123!")
    finally:
        db.close()


@app.get(f"{api}/health", response_model=HealthResponse, tags=["system"])
def health():
    engine = get_engine()
    return HealthResponse(
        status="ok",
        demo_mode=engine.demo_mode,
        models=[ModelInfo(**m) for m in engine.model_info()],
        detail={"environment": settings.environment},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
