"""Audio analysis endpoints (single + batch)."""
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, rate_limiter
from ..models import AnalysisResult, User
from ..schemas import ScanDetail
from ..services.analysis import run_analysis

router = APIRouter(prefix="/analyze", tags=["analyze"], dependencies=[Depends(rate_limiter)])


def _to_detail(db: Session, scan) -> ScanDetail:
    result = db.query(AnalysisResult).filter(AnalysisResult.scan_id == scan.id).first()
    detail = ScanDetail.model_validate(scan)
    detail.file_name = scan.file.original_name if scan.file else ""
    detail.duration_seconds = scan.file.duration_seconds if scan.file else 0.0
    detail.analysis = result.payload if result else None
    return detail


@router.post("", response_model=ScanDetail)
def analyze(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze a single audio file synchronously and return the full result."""
    scan = run_analysis(db, user.id, file)
    return _to_detail(db, scan)


@router.post("/batch", response_model=list[ScanDetail])
def analyze_batch(
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze multiple files. For very large batches use the Celery worker
    (see app/worker.py) by enqueuing `tasks.analyze_file` per upload."""
    results = []
    for f in files:
        scan = run_analysis(db, user.id, f)
        results.append(_to_detail(db, scan))
    return results
