"""Pydantic v2 schemas for request validation and response serialization."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ----------------------------- Auth -----------------------------
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = ""


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: EmailStr
    full_name: str
    is_admin: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --------------------------- API keys ---------------------------
class ApiKeyCreate(BaseModel):
    name: str = "default"


class ApiKeyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    prefix: str
    is_active: bool
    request_count: int
    created_at: datetime


class ApiKeyCreated(ApiKeyOut):
    # The plaintext key is returned exactly once, on creation.
    key: str


# ----------------------------- Scans ----------------------------
class SuspiciousSegment(BaseModel):
    start: float
    end: float
    fake_probability: float
    reason: str


class ForensicMetrics(BaseModel):
    spectral_consistency: float
    voice_modulation: float
    temporal_irregularity: float
    prosody_naturalness: float
    noise_artifact_score: float


class ModelScore(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    model_name: str
    fake_probability: float
    latency_ms: int


class AnalysisPayload(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    verdict: str
    confidence: float
    fake_probability: float
    demo_mode: bool
    processing_ms: int
    model_scores: list[ModelScore]
    forensic_metrics: ForensicMetrics
    suspicious_segments: list[SuspiciousSegment]
    waveform: list[float]          # downsampled amplitude envelope for the UI
    spectrogram: list[list[float]] # small mel-spectrogram preview matrix
    explanation: str


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    status: str
    verdict: str | None
    confidence: float
    fake_probability: float
    processing_ms: int
    demo_mode: bool
    created_at: datetime
    file_name: str = ""
    duration_seconds: float = 0.0


class ScanDetail(ScanOut):
    analysis: AnalysisPayload | None = None


class HistoryResponse(BaseModel):
    total: int
    items: list[ScanOut]


# ----------------------------- Models ---------------------------
class ModelInfo(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    name: str
    architecture: str
    trained: bool
    version: str
    description: str


class HealthResponse(BaseModel):
    status: str
    demo_mode: bool
    models: list[ModelInfo]
    detail: dict[str, Any] = {}
