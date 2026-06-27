"""Celery app + background analysis task for large batch jobs.

The synchronous /analyze endpoint is fine for single files. For high-volume
batch processing, enqueue `analyze_file_task` (e.g. from an API gateway) and
poll the resulting scan via /history/{scan_id}.
"""
from celery import Celery

from .config import settings
from .database import SessionLocal
from .ml.inference import get_engine
from .models import AnalysisResult, ModelLog, Scan, ScanStatus, UploadedFile, Verdict

celery_app = Celery(
    "audioshield",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.task_serializer = "json"
celery_app.conf.result_serializer = "json"
celery_app.conf.accept_content = ["json"]


@celery_app.task(name="audioshield.analyze_file")
def analyze_file_task(scan_id: str) -> dict:
    """Run inference for an already-created (pending) scan row."""
    db = SessionLocal()
    try:
        scan = db.get(Scan, scan_id)
        if not scan:
            return {"error": "scan not found"}
        uf = db.get(UploadedFile, scan.file_id)
        scan.status = ScanStatus.processing
        db.commit()

        analysis = get_engine().analyze(uf.stored_path)
        scan.status = ScanStatus.completed
        scan.verdict = Verdict(analysis["verdict"])
        scan.confidence = analysis["confidence"]
        scan.fake_probability = analysis["fake_probability"]
        scan.processing_ms = analysis["processing_ms"]
        scan.demo_mode = analysis["demo_mode"]
        db.add(AnalysisResult(scan_id=scan.id, payload=analysis))
        for s in analysis["model_scores"]:
            db.add(ModelLog(scan_id=scan.id, model_name=s["model_name"],
                            latency_ms=s["latency_ms"], fake_probability=s["fake_probability"],
                            demo_mode=analysis["demo_mode"]))
        db.commit()
        return {"scan_id": scan.id, "verdict": analysis["verdict"]}
    except Exception as exc:
        if scan:
            scan.status = ScanStatus.failed
            scan.error = str(exc)
            db.commit()
        return {"error": str(exc)}
    finally:
        db.close()
