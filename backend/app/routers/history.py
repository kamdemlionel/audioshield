"""Scan history: list / search / filter / get / delete / re-analyze."""
import os

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import AnalysisResult, ModelLog, Scan, ScanStatus, UploadedFile, User, Verdict
from ..schemas import HistoryResponse, ScanDetail, ScanOut
from ..ml.inference import get_engine

router = APIRouter(prefix="/history", tags=["history"])


def _row_to_out(scan: Scan) -> ScanOut:
    out = ScanOut.model_validate(scan)
    out.file_name = scan.file.original_name if scan.file else ""
    out.duration_seconds = scan.file.duration_seconds if scan.file else 0.0
    return out


@router.get("", response_model=HistoryResponse)
def list_history(
    q: str | None = Query(None, description="Search by file name"),
    verdict: str | None = Query(None, description="Filter: real|fake|uncertain"),
    limit: int = Query(20, le=100),
    offset: int = 0,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Scan).filter(Scan.user_id == user.id).join(UploadedFile, Scan.file_id == UploadedFile.id)
    if q:
        query = query.filter(UploadedFile.original_name.ilike(f"%{q}%"))
    if verdict:
        query = query.filter(Scan.verdict == Verdict(verdict))
    total = query.count()
    rows = query.order_by(Scan.created_at.desc()).offset(offset).limit(limit).all()
    return HistoryResponse(total=total, items=[_row_to_out(r) for r in rows])


@router.get("/{scan_id}", response_model=ScanDetail)
def get_scan(scan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id, Scan.user_id == user.id).first()
    if not scan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    result = db.query(AnalysisResult).filter(AnalysisResult.scan_id == scan.id).first()
    detail = ScanDetail.model_validate(scan)
    detail.file_name = scan.file.original_name if scan.file else ""
    detail.duration_seconds = scan.file.duration_seconds if scan.file else 0.0
    detail.analysis = result.payload if result else None
    return detail


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scan(scan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id, Scan.user_id == user.id).first()
    if not scan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    db.delete(scan)
    db.commit()


@router.post("/{scan_id}/reanalyze", response_model=ScanDetail)
def reanalyze(scan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id, Scan.user_id == user.id).first()
    if not scan or not scan.file:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    if not os.path.exists(scan.file.stored_path):
        raise HTTPException(status.HTTP_410_GONE, "Original audio no longer available")

    analysis = get_engine().analyze(scan.file.stored_path)
    scan.status = ScanStatus.completed
    scan.verdict = Verdict(analysis["verdict"])
    scan.confidence = analysis["confidence"]
    scan.fake_probability = analysis["fake_probability"]
    scan.processing_ms = analysis["processing_ms"]
    scan.demo_mode = analysis["demo_mode"]

    old = db.query(AnalysisResult).filter(AnalysisResult.scan_id == scan.id).first()
    if old:
        db.delete(old)
    db.flush()
    db.add(AnalysisResult(scan_id=scan.id, payload=analysis))
    db.commit()
    db.refresh(scan)

    detail = ScanDetail.model_validate(scan)
    detail.file_name = scan.file.original_name
    detail.duration_seconds = scan.file.duration_seconds
    detail.analysis = analysis
    return detail
