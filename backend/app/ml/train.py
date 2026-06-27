"""Training pipeline for the spoof detectors.

Real, runnable training code. Point it at an ASVspoof 2019/2021 LA protocol
folder (or any folder of labelled audio) and it will train, evaluate with
Accuracy + Equal Error Rate (EER), and save weights the inference engine loads.

Expected data layout (ASVspoof LA style)::

    DATA_ROOT/
      flac/                      # *.flac files
      protocol.txt              # lines: "<spk> <utt_id> - - <bonafide|spoof>"

Usage::

    python -m app.ml.train --data-root /data/asvspoof2019_LA --model cnn --epochs 20

This does not download the dataset (it is access-controlled). See ml/README.
"""
from __future__ import annotations

import argparse
import os

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

from ..config import settings
from . import features as F
from .architectures import SpoofCNN, SpoofTransformer
from .inference import _fixed_mel


class ASVspoofDataset(Dataset):
    def __init__(self, data_root: str, protocol: str):
        self.root = data_root
        self.items: list[tuple[str, int]] = []
        with open(protocol) as fh:
            for line in fh:
                parts = line.split()
                if len(parts) < 5:
                    continue
                utt_id, label = parts[1], parts[-1].lower()
                path = os.path.join(data_root, "flac", f"{utt_id}.flac")
                if not os.path.exists(path):
                    path = os.path.join(data_root, f"{utt_id}.wav")
                if os.path.exists(path):
                    self.items.append((path, 1 if label == "spoof" else 0))

    def __len__(self):
        return len(self.items)

    def __getitem__(self, idx):
        path, label = self.items[idx]
        y, sr = F.load_audio(path)
        feats = F.extract_features(y, sr)
        mel = _fixed_mel(feats.log_mel).squeeze(0)  # (1,M,T)
        return mel, torch.tensor(float(label))


def compute_eer(labels: np.ndarray, scores: np.ndarray) -> float:
    """Equal Error Rate from raw P(fake) scores."""
    thresholds = np.linspace(0, 1, 1000)
    far, frr = [], []
    pos = scores[labels == 1]
    neg = scores[labels == 0]
    for t in thresholds:
        frr.append(np.mean(pos < t) if pos.size else 0.0)
        far.append(np.mean(neg >= t) if neg.size else 0.0)
    far, frr = np.array(far), np.array(frr)
    idx = int(np.nanargmin(np.abs(far - frr)))
    return float((far[idx] + frr[idx]) / 2)


def train(args):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    protocol = args.protocol or os.path.join(args.data_root, "protocol.txt")
    ds = ASVspoofDataset(args.data_root, protocol)
    if len(ds) == 0:
        raise SystemExit("No samples found — check --data-root / --protocol.")

    n_val = max(1, int(len(ds) * 0.1))
    train_ds, val_ds = torch.utils.data.random_split(ds, [len(ds) - n_val, n_val])
    train_dl = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=args.workers)
    val_dl = DataLoader(val_ds, batch_size=args.batch_size, num_workers=args.workers)

    model = (SpoofCNN if args.model == "cnn" else SpoofTransformer)(n_mels=settings.n_mels).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    crit = torch.nn.BCEWithLogitsLoss()

    for epoch in range(args.epochs):
        model.train()
        for mel, label in train_dl:
            mel, label = mel.to(device), label.to(device)
            opt.zero_grad()
            loss = crit(model(mel), label)
            loss.backward()
            opt.step()

        # validation
        model.eval()
        scores, labels = [], []
        with torch.no_grad():
            for mel, label in val_dl:
                p = torch.sigmoid(model(mel.to(device))).cpu().numpy()
                scores.extend(p.tolist())
                labels.extend(label.numpy().tolist())
        scores, labels = np.array(scores), np.array(labels)
        acc = float(np.mean((scores >= 0.5) == labels))
        eer = compute_eer(labels, scores)
        print(f"epoch {epoch+1}/{args.epochs}  acc={acc:.4f}  eer={eer:.4f}")

    os.makedirs(settings.model_weights_path, exist_ok=True)
    out = os.path.join(settings.model_weights_path, f"{args.model}.pt")
    torch.save(model.state_dict(), out)
    print(f"saved weights -> {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Train AudioShield spoof detectors")
    p.add_argument("--data-root", required=True)
    p.add_argument("--protocol", default=None)
    p.add_argument("--model", choices=["cnn", "transformer"], default="cnn")
    p.add_argument("--epochs", type=int, default=20)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--lr", type=float, default=3e-4)
    p.add_argument("--workers", type=int, default=2)
    train(p.parse_args())
