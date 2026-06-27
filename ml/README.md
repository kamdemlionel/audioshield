# AudioShield — ML training guide

The platform's detection quality comes entirely from the weights you train here.
Out of the box the models are randomly initialized and the app runs in **demo
mode**. This guide takes you from raw dataset to real `.pt` weights the inference
engine loads automatically.

## 1. Get the data (ASVspoof)

The ASVspoof 2019 and 2021 corpora are **access-controlled** and cannot be
redistributed here. Request access and download from the official source:

- ASVspoof 2019: <https://www.asvspoof.org/database> (LA — Logical Access track)
- ASVspoof 2021: <https://www.asvspoof.org/database>

You can also train on any folder of labelled `bonafide` / `spoof` audio that
follows the protocol format below.

## 2. Expected layout

```
DATA_ROOT/
  flac/                 # or *.wav files
    LA_T_1000137.flac
    ...
  protocol.txt          # ASVspoof CM protocol, one line per utterance:
                        #   <speaker> <utt_id> - - <bonafide|spoof>
```

## 3. Train

From the `backend/` directory (so the `app` package is importable):

```bash
cd backend
pip install -r requirements.txt

# Train the CNN
python -m app.ml.train --data-root /data/ASVspoof2019_LA --model cnn --epochs 25

# Train the Transformer
python -m app.ml.train --data-root /data/ASVspoof2019_LA --model transformer --epochs 25
```

Each run prints per-epoch **Accuracy** and **Equal Error Rate (EER)** on a held-out
split and saves weights to `MODEL_WEIGHTS_PATH` (default `./weights`) as
`cnn.pt` / `transformer.pt`.

## 4. Activate real detection

Place `cnn.pt` and `transformer.pt` in the `weights/` directory mounted into the
backend container (see `docker-compose.yml`). On the next request the inference
engine loads them, `demo_mode` flips to `false`, and the demo banners disappear.

Verify:
```bash
curl http://localhost:8080/api/health
# -> {"status":"ok","demo_mode":false, "models":[{"name":"cnn","trained":true}, ...]}
```

## 5. Notes on reaching the target metrics

The architecture is designed to reach the ASVspoof neighbourhood of **≥95%
accuracy / ≤0.05 EER**, but hitting that in practice depends on:

- Training on the full LA training partition (not a tiny subset).
- Data augmentation (codec/compression, additive noise, RawBoost-style perturbations).
- A fixed-length input strategy (the loader pads/crops to 256 mel frames; tune for
  your clip lengths) and class balancing.
- Sufficient epochs and learning-rate scheduling on a GPU.

Treat the included pipeline as a correct, extensible baseline rather than a
state-of-the-art recipe.
