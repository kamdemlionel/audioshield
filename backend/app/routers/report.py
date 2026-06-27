"""PDF forensic report generation & download."""
import os

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import AnalysisResult, Report, Scan, User
from ..services.report import generate_report

router = APIRouter(prefix="/report", tags=["report"])


@router.get("/{scan_id}")
def download_report(scan_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id, Scan.user_id == user.id).first()
    if not scan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    result = db.query(AnalysisResult).filter(AnalysisResult.scan_id == scan.id).first()
    if not result:
        raise HTTPException(status.HTTP_409_CONFLICT, "Scan has no analysis result yet")

    report = db.query(Report).filter(Report.scan_id == scan.id).first()
    if not report or not os.path.exists(report.pdf_path):
        file_meta = {
            "original_name": scan.file.original_name,
            "duration_seconds": scan.file.duration_seconds,
            "sample_rate": scan.file.sample_rate,
            "size_bytes": scan.file.size_bytes,
            "sha256": scan.file.sha256,
        }
        pdf_path = generate_report(scan, result.payload, file_meta)
        if report:
            report.pdf_path = pdf_path
        else:
            report = Report(scan_id=scan.id, pdf_path=pdf_path)
            db.add(report)
        db.commit()

    return FileResponse(report.pdf_path, media_type="application/pdf",
                        filename=f"audioshield_report_{scan.id[:8]}.pdf")
