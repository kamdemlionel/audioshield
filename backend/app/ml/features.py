"""Audio I/O and feature extraction.

Everything here is real, working signal processing built on librosa/numpy:
  * load + resample + peak normalize
  * MFCC and log-mel spectrogram (the model inputs)
  * a set of interpretable forensic metrics derived from the spectrogram /
    signal that the UI surfaces (spectral consistency, prosody, etc.)

The forensic metrics are heuristic descriptors of the signal. They are useful
context for a human reviewer; they are NOT a substitute for a trained model.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import librosa
import numpy as np

from ..config import settings


@dataclass
class AudioFeatures:
    waveform: np.ndarray            # (n_samples,) float32, normalized
    sample_rate: int
    duration: float
    mfcc: np.ndarray                # (n_mfcc, T)
    log_mel: np.ndarray             # (n_mels, T)
    forensic: dict = field(default_factory=dict)


def file_sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def load_audio(path: str, sr: int | None = None) -> tuple[np.ndarray, int]:
    """Load mono audio at the target sample rate and peak-normalize it."""
    sr = sr or settings.sample_rate
    y, file_sr = librosa.load(path, sr=sr, mono=True)
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    if peak > 0:
        y = y / peak
    return y.astype(np.float32), sr


def extract_features(y: np.ndarray, sr: int) -> AudioFeatures:
    duration = float(len(y) / sr) if sr else 0.0

    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=settings.n_mfcc)
    mel = librosa.feature.melspectrogram(y=y, sr=sr, n_mels=settings.n_mels)
    log_mel = librosa.power_to_db(mel, ref=np.max)

    forensic = compute_forensic_metrics(y, sr, log_mel)

    return AudioFeatures(
        waveform=y,
        sample_rate=sr,
        duration=duration,
        mfcc=mfcc.astype(np.float32),
        log_mel=log_mel.astype(np.float32),
        forensic=forensic,
    )


def _clip01(x: float) -> float:
    return float(max(0.0, min(1.0, x)))


def compute_forensic_metrics(y: np.ndarray, sr: int, log_mel: np.ndarray) -> dict:
    """Interpretable descriptors. Each is mapped to roughly 0..1 where higher
    generally means 'more natural / more consistent' unless noted."""
    if y.size == 0:
        return {
            "spectral_consistency": 0.0,
            "voice_modulation": 0.0,
            "temporal_irregularity": 0.0,
            "prosody_naturalness": 0.0,
            "noise_artifact_score": 0.0,
        }

    # Spectral consistency: low frame-to-frame variance of the spectral
    # centroid suggests an unnaturally "smooth" (often synthetic) spectrum.
    centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    centroid_cv = np.std(centroid) / (np.mean(centroid) + 1e-6)
    spectral_consistency = _clip01(1.0 - centroid_cv)

    # Voice modulation: pitch (F0) variability via the yin estimator.
    try:
        f0 = librosa.yin(y, fmin=65, fmax=400, sr=sr)
        f0 = f0[np.isfinite(f0)]
        voice_modulation = _clip01(np.std(f0) / 60.0) if f0.size else 0.0
    except Exception:
        voice_modulation = 0.0

    # Temporal irregularity: variability of short-term energy (higher = more
    # bursty / irregular, which can be a synthesis artifact). Reported as-is.
    rms = librosa.feature.rms(y=y)[0]
    temporal_irregularity = _clip01(np.std(rms) / (np.mean(rms) + 1e-6))

    # Prosody naturalness: rhythm regularity from the onset envelope autocorr.
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    if onset_env.size > 4:
        ac = librosa.autocorrelate(onset_env)
        prosody_naturalness = _clip01(np.max(ac[1:]) / (ac[0] + 1e-6))
    else:
        prosody_naturalness = 0.5

    # Noise artifact score: very high frequency energy ratio. Synthetic audio
    # sometimes shows abnormal high-band energy. Higher = more artifacts.
    S = np.abs(librosa.stft(y))
    freqs = librosa.fft_frequencies(sr=sr)
    high_band = S[freqs > 0.4 * (sr / 2)].sum()
    total = S.sum() + 1e-6
    noise_artifact_score = _clip01(high_band / total * 3.0)

    return {
        "spectral_consistency": round(spectral_consistency, 4),
        "voice_modulation": round(voice_modulation, 4),
        "temporal_irregularity": round(temporal_irregularity, 4),
        "prosody_naturalness": round(prosody_naturalness, 4),
        "noise_artifact_score": round(noise_artifact_score, 4),
    }


def waveform_envelope(y: np.ndarray, points: int = 240) -> list[float]:
    """Downsample to a fixed-length amplitude envelope for the UI waveform."""
    if y.size == 0:
        return [0.0] * points
    hop = max(1, len(y) // points)
    env = [float(np.max(np.abs(y[i : i + hop]))) for i in range(0, len(y), hop)]
    env = env[:points] + [0.0] * max(0, points - len(env))
    return [round(v, 4) for v in env]


def spectrogram_preview(log_mel: np.ndarray, rows: int = 32, cols: int = 64) -> list[list[float]]:
    """Resize the log-mel spectrogram to a small normalized matrix (0..1)."""
    if log_mel.size == 0:
        return [[0.0] * cols for _ in range(rows)]
    m = log_mel
    # normalize to 0..1
    m = (m - m.min()) / (m.max() - m.min() + 1e-6)
    # simple bilinear-ish resize via index sampling
    r_idx = np.linspace(0, m.shape[0] - 1, rows).astype(int)
    c_idx = np.linspace(0, m.shape[1] - 1, cols).astype(int)
    small = m[np.ix_(r_idx, c_idx)]
    return [[round(float(v), 3) for v in row] for row in small]
