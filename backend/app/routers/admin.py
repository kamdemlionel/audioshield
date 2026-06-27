"""Model metadata + admin analytics endpoints."""
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_admin
from ..ml.inference import get_engine
from ..models import ApiKey, ModelLog, Scan, ScanStatus, User, Verdict
from ..schemas import HealthResponse, ModelInfo

router = APIRouter(tags=["models"])


@router.get("/models", response_model=list[ModelInfo])
def list_models(_: User = Depends(get_current_user)):
    return [ModelInfo(**m) for m in get_engine().model_info()]


@router.get("/admin/stats")
def admin_stats(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    total_users = db.query(func.count(User.id)).scalar()
    total_scans = db.query(func.count(Scan.id)).scalar()
    by_verdict = dict(
        db.query(Scan.verdict, func.count(Scan.id)).group_by(Scan.verdict).all()
    )
    avg_latency = db.query(func.avg(ModelLog.latency_ms)).scalar() or 0
    api_requests = db.query(func.sum(ApiKey.request_count)).scalar() or 0
    return {
        "total_users": total_users,
        "total_scans": total_scans,
        "scans_by_verdict": {
            "real": by_verdict.get(Verdict.real, 0),
            "fake": by_verdict.get(Verdict.fake, 0),
            "uncertain": by_verdict.get(Verdict.uncertain, 0),
        },
        "avg_inference_latency_ms": round(float(avg_latency), 1),
        "total_api_requests": int(api_requests),
        "demo_mode": get_engine().demo_mode,
    }


@router.get("/admin/users")
def admin_users(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).limit(200).all()
    return [
        {
            "id": u.id, "email": u.email, "full_name": u.full_name,
            "is_admin": u.is_admin, "is_active": u.is_active,
            "scans": db.query(func.count(Scan.id)).filter(Scan.user_id == u.id).scalar(),
            "created_at": u.created_at,
        }
        for u in users
    ]
