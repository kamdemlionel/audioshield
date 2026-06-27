"""Orchestration service tying together upload validation, the inference
engine and persistence. Used by both the sync analyze endpoint and the Celery
batch worker."""
from __future__ import annotations

import os
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..config import settings
from ..ml import features as F
from ..ml.inference import get_engine
from ..models import (
    AnalysisResult,
    ModelLog,
    Scan,
    ScanStatus,
    UploadedFile,
    Verdict,
)


def _validate_and_store(file: UploadFile) -> tuple[str, str, int]:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in settings.allowed_extensions:
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"Unsupported file type '{ext}'. Allowed: {sorted(settings.allowed_extensions)}")

    os.makedirs(settings.upload_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4()}{ext}"
    stored_path = os.path.join(settings.upload_dir, stored_name)

    size = 0
    max_bytes = settings.max_upload_mb * 1024 * 1024
    with open(stored_path, "wb") as out:
        while chunk := file.file.read(1024 * 1024):
            size += len(chunk)
            if size > max_bytes:
                out.close()
                os.remove(stored_path)
                raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                                    f"File exceeds {settings.max_upload_mb} MB limit")
            out.write(chunk)
    return stored_path, file.filename or stored_name, size


def run_analysis(db: Session, user_id: str, file: UploadFile) -> Scan:
    stored_path, original_name, size = _validate_and_store(file)

    # Duration validation
    try:
        y, sr = F.load_audio(stored_path)
        duration = len(y) / sr if sr else 0.0
    except Exception as exc:
        os.remove(stored_path)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Could not decode audio: {exc}")

    if duration < settings.min_audio_seconds:
        os.remove(stored_path)
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"Audio too short (min {settings.min_audio_seconds}s)")
    if duration > settings.max_audio_seconds:
        os.remove(stored_path)
        raise HTTPException(status.HTTP_400_BAD_REQUEST,
                            f"Audio too long (max {settings.max_audio_seconds}s)")

    uf = UploadedFile(
        original_name=original_name,
        stored_path=stored_path,
        content_type=file.content_type or "",
        size_bytes=size,
        duration_seconds=duration,
        sample_rate=sr,
        sha256=F.file_sha256(stored_path),
    )
    db.add(uf)
    db.flush()

    scan = Scan(user_id=user_id, file_id=uf.id, status=ScanStatus.processing)
    db.add(scan)
    db.flush()

    try:
        analysis = get_engine().analyze(stored_path)
    except Exception as exc:
        scan.status = ScanStatus.failed
        scan.error = str(exc)
        db.commit()
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, f"Analysis failed: {exc}")

    scan.status = ScanStatus.completed
    scan.verdict = Verdict(analysis["verdict"])
    scan.confidence = analysis["confidence"]
    scan.fake_probability = analysis["fake_probability"]
    scan.processing_ms = analysis["processing_ms"]
    scan.demo_mode = analysis["demo_mode"]

    db.add(AnalysisResult(scan_id=scan.id, payload=analysis))
    for s in analysis["model_scores"]:
        db.add(ModelLog(
            scan_id=scan.id, model_name=s["model_name"], latency_ms=s["latency_ms"],
            fake_probability=s["fake_probability"], demo_mode=analysis["demo_mode"],
        ))
    db.commit()
    db.refresh(scan)
    return scan
