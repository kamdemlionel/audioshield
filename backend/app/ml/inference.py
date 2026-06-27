"""Inference engine.

Loads trained weights from settings.model_weights_path when present. If no
weights are found the engine runs in DEMO MODE: it still produces a structured,
deterministic result so the whole product is explorable end to end, but the
verdict is explicitly flagged `demo_mode=True` and MUST NOT be treated as a
validated forensic judgement. We never fabricate accuracy.
"""
from __future__ import annotations

import os
import time

import numpy as np
import torch

from ..config import settings
from . import features as F
from .architectures import SpoofCNN, SpoofTransformer

_DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


def _fixed_mel(log_mel: np.ndarray, target_t: int = 256) -> torch.Tensor:
    """Pad/crop the time axis to a fixed width and return (1,1,M,T)."""
    m = log_mel
    if m.shape[1] < target_t:
        m = np.pad(m, ((0, 0), (0, target_t - m.shape[1])), mode="constant", constant_values=m.min())
    else:
        m = m[:, :target_t]
    # standardize
    m = (m - m.mean()) / (m.std() + 1e-6)
    return torch.from_numpy(m).float().unsqueeze(0).unsqueeze(0)


class InferenceEngine:
    def __init__(self):
        self.models: dict[str, torch.nn.Module] = {}
        self.trained: dict[str, bool] = {}
        self._load()

    def _load(self):
        builders = {
            "cnn": SpoofCNN(n_mels=settings.n_mels),
            "transformer": SpoofTransformer(n_mels=settings.n_mels),
        }
        for name, model in builders.items():
            weight_path = os.path.join(settings.model_weights_path, f"{name}.pt")
            trained = False
            if os.path.exists(weight_path):
                try:
                    state = torch.load(weight_path, map_location=_DEVICE)
                    model.load_state_dict(state)
                    trained = True
                except Exception as exc:  # corrupt / mismatched checkpoint
                    print(f"[InferenceEngine] failed to load {weight_path}: {exc}")
            model.to(_DEVICE).eval()
            self.models[name] = model
            self.trained[name] = trained

    @property
    def demo_mode(self) -> bool:
        # Demo mode unless every member model has real trained weights.
        return not all(self.trained.values())

    def model_info(self) -> list[dict]:
        meta = {
            "cnn": SpoofCNN.architecture,
            "transformer": SpoofTransformer.architecture,
        }
        return [
            {
                "name": name,
                "architecture": meta[name],
                "trained": self.trained[name],
                "version": "0.1.0",
                "description": "ASVspoof-style anti-spoofing classifier.",
            }
            for name in self.models
        ]

    # ---------------------------------------------------------------
    def _demo_probability(self, feats: F.AudioFeatures) -> float:
        """Deterministic pseudo-score from forensic descriptors so the demo is
        explorable. Clearly NOT a validated detector — used only when untrained."""
        fm = feats.forensic
        # Combine descriptors into a plausible-looking but heuristic fake score.
        score = (
            0.35 * fm["noise_artifact_score"]
            + 0.30 * (1.0 - fm["prosody_naturalness"])
            + 0.20 * fm["spectral_consistency"]      # over-smooth spectra
            + 0.15 * (1.0 - fm["voice_modulation"])  # flat pitch
        )
        return float(max(0.02, min(0.98, score)))

    def _model_probability(self, model: torch.nn.Module, mel: torch.Tensor) -> float:
        with torch.no_grad():
            logit = model(mel.to(_DEVICE))
            return float(torch.sigmoid(logit).item())

    # ---------------------------------------------------------------
    def analyze(self, audio_path: str) -> dict:
        t0 = time.perf_counter()
        y, sr = F.load_audio(audio_path)
        feats = F.extract_features(y, sr)
        mel = _fixed_mel(feats.log_mel)

        model_scores = []
        probs = []
        for name, model in self.models.items():
            mt0 = time.perf_counter()
            if self.trained[name]:
                p = self._model_probability(model, mel)
            else:
                p = self._demo_probability(feats)
            latency = int((time.perf_counter() - mt0) * 1000)
            model_scores.append({"model_name": name, "fake_probability": round(p, 4), "latency_ms": latency})
            probs.append(p)

        fake_prob = float(np.mean(probs)) if probs else 0.5
        if fake_prob >= 0.6:
            verdict = "fake"
        elif fake_prob <= 0.4:
            verdict = "real"
        else:
            verdict = "uncertain"
        confidence = abs(fake_prob - 0.5) * 2  # distance from the decision boundary

        suspicious = self._suspicious_segments(y, sr, fake_prob)
        processing_ms = int((time.perf_counter() - t0) * 1000)

        return {
            "verdict": verdict,
            "confidence": round(confidence, 4),
            "fake_probability": round(fake_prob, 4),
            "demo_mode": self.demo_mode,
            "processing_ms": processing_ms,
            "model_scores": model_scores,
            "forensic_metrics": feats.forensic,
            "suspicious_segments": suspicious,
            "waveform": F.waveform_envelope(y),
            "spectrogram": F.spectrogram_preview(feats.log_mel),
            "explanation": self._explanation(verdict, fake_prob, feats.forensic, self.demo_mode),
            "duration_seconds": round(feats.duration, 3),
            "sample_rate": sr,
        }

    def _suspicious_segments(self, y: np.ndarray, sr: int, base_prob: float) -> list[dict]:
        """Slide a window across the clip and flag higher-suspicion regions
        using the local noise-artifact descriptor."""
        if y.size == 0:
            return []
        import librosa
        win = int(sr * 1.0)
        hop = int(sr * 0.5)
        segs = []
        for start in range(0, max(1, len(y) - win), hop):
            chunk = y[start : start + win]
            if chunk.size < sr * 0.2:
                continue
            S = np.abs(librosa.stft(chunk))
            freqs = librosa.fft_frequencies(sr=sr)
            high = S[freqs > 0.4 * (sr / 2)].sum() / (S.sum() + 1e-6)
            local = float(max(0.0, min(1.0, base_prob * 0.6 + high * 1.5)))
            if local > 0.6:
                segs.append({
                    "start": round(start / sr, 2),
                    "end": round((start + win) / sr, 2),
                    "fake_probability": round(local, 3),
                    "reason": "Elevated high-frequency artifact energy",
                })
        return segs[:20]

    @staticmethod
    def _explanation(verdict: str, prob: float, fm: dict, demo: bool) -> str:
        prefix = ("[DEMO MODE — no trained weights loaded; this verdict is illustrative "
                  "and not a validated forensic result] ") if demo else ""
        verdict_text = {
            "fake": "shows characteristics consistent with AI-generated or manipulated audio",
            "real": "is consistent with authentic human speech",
            "uncertain": "is ambiguous; the models did not reach a confident verdict",
        }[verdict]
        return (
            f"{prefix}The analyzed audio {verdict_text} "
            f"(ensemble P(fake) = {prob:.2f}). Spectral consistency "
            f"{fm['spectral_consistency']:.2f}, prosody naturalness "
            f"{fm['prosody_naturalness']:.2f}, noise-artifact score "
            f"{fm['noise_artifact_score']:.2f}."
        )


# Singleton — loaded once per process.
_engine: InferenceEngine | None = None


def get_engine() -> InferenceEngine:
    global _engine
    if _engine is None:
        _engine = InferenceEngine()
    return _engine
