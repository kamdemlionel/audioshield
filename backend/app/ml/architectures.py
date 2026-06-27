"""Deep-learning architectures for spoof/deepfake detection.

These are real, trainable PyTorch modules. Inputs are log-mel spectrograms of
shape (B, 1, n_mels, T). Each model outputs a single logit = P(fake).

  * SpoofCNN        — light 2D-CNN over the mel spectrogram (the classic
                      LCNN/ResNet-style front end used on ASVspoof).
  * SpoofTransformer— treats spectrogram frames as a sequence and runs a
                      Transformer encoder with a learned [CLS] token.
  * Ensemble        — averages the calibrated probabilities of its members.

Train them with ml-style data using app/ml/train.py, then drop the resulting
.pt files in the weights directory for the inference engine to pick up.
"""
from __future__ import annotations

import torch
import torch.nn as nn


class SpoofCNN(nn.Module):
    name = "cnn"
    architecture = "2D-CNN (4 conv blocks + global pool)"

    def __init__(self, n_mels: int = 128):
        super().__init__()
        self.features = nn.Sequential(
            self._block(1, 32),
            self._block(32, 64),
            self._block(64, 128),
            self._block(128, 128),
        )
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.ReLU(inplace=True),
            nn.Linear(64, 1),
        )

    @staticmethod
    def _block(cin: int, cout: int) -> nn.Sequential:
        return nn.Sequential(
            nn.Conv2d(cin, cout, kernel_size=3, padding=1),
            nn.BatchNorm2d(cout),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # x: (B,1,M,T)
        x = self.features(x)
        x = self.pool(x)
        return self.head(x).squeeze(-1)  # (B,)


class SpoofTransformer(nn.Module):
    name = "transformer"
    architecture = "Transformer encoder (4 layers, 4 heads) + CLS token"

    def __init__(self, n_mels: int = 128, d_model: int = 192, nhead: int = 4, layers: int = 4):
        super().__init__()
        self.input_proj = nn.Linear(n_mels, d_model)
        self.cls_token = nn.Parameter(torch.zeros(1, 1, d_model))
        self.pos = nn.Parameter(torch.randn(1, 1024, d_model) * 0.02)
        enc_layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=nhead, dim_feedforward=d_model * 4,
            dropout=0.2, batch_first=True, activation="gelu",
        )
        self.encoder = nn.TransformerEncoder(enc_layer, num_layers=layers)
        self.norm = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # x: (B,1,M,T)
        b, _, m, t = x.shape
        seq = x.squeeze(1).transpose(1, 2)        # (B, T, M)
        seq = self.input_proj(seq)                # (B, T, d_model)
        cls = self.cls_token.expand(b, -1, -1)    # (B, 1, d_model)
        seq = torch.cat([cls, seq], dim=1)        # (B, T+1, d_model)
        seq = seq + self.pos[:, : seq.size(1)]
        seq = self.encoder(seq)
        cls_out = self.norm(seq[:, 0])            # (B, d_model)
        return self.head(cls_out).squeeze(-1)     # (B,)


class Ensemble(nn.Module):
    """Probability-level ensemble of any number of member models."""

    name = "ensemble"
    architecture = "Mean of member probabilities (CNN + Transformer)"

    def __init__(self, members: list[nn.Module], weights: list[float] | None = None):
        super().__init__()
        self.members = nn.ModuleList(members)
        if weights is None:
            weights = [1.0 / len(members)] * len(members)
        self.register_buffer("w", torch.tensor(weights))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        probs = torch.stack([torch.sigmoid(m(x)) for m in self.members], dim=0)  # (N,B)
        return (probs * self.w.view(-1, 1)).sum(0)  # (B,) already a probability


def build_models(n_mels: int = 128) -> dict[str, nn.Module]:
    cnn = SpoofCNN(n_mels=n_mels)
    transformer = SpoofTransformer(n_mels=n_mels)
    return {"cnn": cnn, "transformer": transformer}
