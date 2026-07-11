"""Deep-learning architectures for spoof/deepfake detection.

These are real, trainable PyTorch modules. Inputs are log-mel spectrograms of
shape (B, 1, n_mels, T). Each model outputs a single logit = P(fake).

  * SpoofCNN        — light 2D-CNN over the mel spectrogram (the classic
                      LCNN/ResNet-style front end used on ASVspoof).
  * SpoofTransformer— treats spectrogram frames as a sequence and runs a
                      Transformer encoder with a learned [CLS] token.
  * Ensemble        — averages the calibrated probabilities of its members.
  * AASIST          — Audio Anti-Spoofing using Integrated Spectro-Temporal
                      Graph Attention Networks (Jung et al., ICASSP 2022).
                      Takes raw waveform (B, 64600), outputs (last_hidden, logits).
                      Pre-trained on ASVspoof 2019 LA — use AASIST.pth weights.

Train SpoofCNN/SpoofTransformer with ml-style data using app/ml/train.py, then
drop the resulting .pt files in the weights directory for the inference engine.
"""
from __future__ import annotations

import random
from typing import Union

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch import Tensor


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


# ---------------------------------------------------------------------------
# AASIST — Audio Anti-Spoofing using Integrated Spectro-Temporal Graph
# Attention Networks (Jung et al., ICASSP 2022).
# Source: https://github.com/clovaai/aasist  (MIT licence, © 2021 NAVER Corp.)
# ---------------------------------------------------------------------------

class _GraphAttentionLayer(nn.Module):
    def __init__(self, in_dim, out_dim, **kwargs):
        super().__init__()
        self.att_proj = nn.Linear(in_dim, out_dim)
        self.att_weight = self._init_new_params(out_dim, 1)
        self.proj_with_att = nn.Linear(in_dim, out_dim)
        self.proj_without_att = nn.Linear(in_dim, out_dim)
        self.bn = nn.BatchNorm1d(out_dim)
        self.input_drop = nn.Dropout(p=0.2)
        self.act = nn.SELU(inplace=True)
        self.temp = kwargs.get("temperature", 1.0)

    def forward(self, x):
        x = self.input_drop(x)
        att_map = self._derive_att_map(x)
        x = self._project(x, att_map)
        x = self._apply_BN(x)
        return self.act(x)

    def _pairwise_mul_nodes(self, x):
        nb_nodes = x.size(1)
        x = x.unsqueeze(2).expand(-1, -1, nb_nodes, -1)
        return x * x.transpose(1, 2)

    def _derive_att_map(self, x):
        att_map = torch.tanh(self.att_proj(self._pairwise_mul_nodes(x)))
        att_map = torch.matmul(att_map, self.att_weight) / self.temp
        return F.softmax(att_map, dim=-2)

    def _project(self, x, att_map):
        return self.proj_with_att(torch.matmul(att_map.squeeze(-1), x)) + self.proj_without_att(x)

    def _apply_BN(self, x):
        org = x.size()
        return self.bn(x.view(-1, org[-1])).view(org)

    def _init_new_params(self, *size):
        p = nn.Parameter(torch.FloatTensor(*size))
        nn.init.xavier_normal_(p)
        return p


class _HtrgGraphAttentionLayer(nn.Module):
    def __init__(self, in_dim, out_dim, **kwargs):
        super().__init__()
        self.proj_type1 = nn.Linear(in_dim, in_dim)
        self.proj_type2 = nn.Linear(in_dim, in_dim)
        self.att_proj = nn.Linear(in_dim, out_dim)
        self.att_projM = nn.Linear(in_dim, out_dim)
        self.att_weight11 = self._init_new_params(out_dim, 1)
        self.att_weight22 = self._init_new_params(out_dim, 1)
        self.att_weight12 = self._init_new_params(out_dim, 1)
        self.att_weightM = self._init_new_params(out_dim, 1)
        self.proj_with_att = nn.Linear(in_dim, out_dim)
        self.proj_without_att = nn.Linear(in_dim, out_dim)
        self.proj_with_attM = nn.Linear(in_dim, out_dim)
        self.proj_without_attM = nn.Linear(in_dim, out_dim)
        self.bn = nn.BatchNorm1d(out_dim)
        self.input_drop = nn.Dropout(p=0.2)
        self.act = nn.SELU(inplace=True)
        self.temp = kwargs.get("temperature", 1.0)

    def forward(self, x1, x2, master=None):
        num_type1, num_type2 = x1.size(1), x2.size(1)
        x1 = self.proj_type1(x1)
        x2 = self.proj_type2(x2)
        x = torch.cat([x1, x2], dim=1)
        if master is None:
            master = torch.mean(x, dim=1, keepdim=True)
        x = self.input_drop(x)
        att_map = self._derive_att_map(x, num_type1, num_type2)
        master = self._update_master(x, master)
        x = self._project(x, att_map)
        x = self._apply_BN(x)
        x = self.act(x)
        return x.narrow(1, 0, num_type1), x.narrow(1, num_type1, num_type2), master

    def _update_master(self, x, master):
        att_map = self._derive_att_map_master(x, master)
        return self.proj_with_attM(torch.matmul(att_map.squeeze(-1).unsqueeze(1), x)) + self.proj_without_attM(master)

    def _pairwise_mul_nodes(self, x):
        nb = x.size(1)
        return x.unsqueeze(2).expand(-1, -1, nb, -1) * x.unsqueeze(1).expand(-1, nb, -1, -1)

    def _derive_att_map_master(self, x, master):
        att = torch.tanh(self.att_projM(x * master))
        return F.softmax(torch.matmul(att, self.att_weightM) / self.temp, dim=-2)

    def _derive_att_map(self, x, n1, n2):
        att_map = torch.tanh(self.att_proj(self._pairwise_mul_nodes(x)))
        board = torch.zeros_like(att_map[:, :, :, 0]).unsqueeze(-1)
        board[:, :n1, :n1, :] = torch.matmul(att_map[:, :n1, :n1, :], self.att_weight11)
        board[:, n1:, n1:, :] = torch.matmul(att_map[:, n1:, n1:, :], self.att_weight22)
        board[:, :n1, n1:, :] = torch.matmul(att_map[:, :n1, n1:, :], self.att_weight12)
        board[:, n1:, :n1, :] = torch.matmul(att_map[:, n1:, :n1, :], self.att_weight12)
        return F.softmax(board / self.temp, dim=-2)

    def _project(self, x, att_map):
        return self.proj_with_att(torch.matmul(att_map.squeeze(-1), x)) + self.proj_without_att(x)

    def _apply_BN(self, x):
        org = x.size()
        return self.bn(x.view(-1, org[-1])).view(org)

    def _init_new_params(self, *size):
        p = nn.Parameter(torch.FloatTensor(*size))
        nn.init.xavier_normal_(p)
        return p


class _GraphPool(nn.Module):
    def __init__(self, k: float, in_dim: int, p: Union[float, int]):
        super().__init__()
        self.k = k
        self.sigmoid = nn.Sigmoid()
        self.proj = nn.Linear(in_dim, 1)
        self.drop = nn.Dropout(p=p) if p > 0 else nn.Identity()

    def forward(self, h):
        scores = self.sigmoid(self.proj(self.drop(h)))
        _, n_nodes, n_feat = h.size()
        n_nodes = max(int(n_nodes * self.k), 1)
        _, idx = torch.topk(scores, n_nodes, dim=1)
        idx = idx.expand(-1, -1, n_feat)
        return torch.gather(h * scores, 1, idx)


class _SincConv(nn.Module):
    @staticmethod
    def _to_mel(hz): return 2595 * np.log10(1 + hz / 700)
    @staticmethod
    def _to_hz(mel): return 700 * (10 ** (mel / 2595) - 1)

    def __init__(self, out_channels, kernel_size, sample_rate=16000):
        super().__init__()
        if kernel_size % 2 == 0:
            kernel_size += 1
        self.out_channels = out_channels
        self.kernel_size = kernel_size
        self.sample_rate = sample_rate

        NFFT = 512
        f = int(sample_rate / 2) * np.linspace(0, 1, int(NFFT / 2) + 1)
        fmel = self._to_mel(f)
        filbands = self._to_hz(np.linspace(fmel.min(), fmel.max(), out_channels + 1))

        hsupp = torch.arange(-(kernel_size - 1) / 2, (kernel_size - 1) / 2 + 1)
        band_pass = torch.zeros(out_channels, kernel_size)
        for i in range(len(filbands) - 1):
            fmin, fmax = filbands[i], filbands[i + 1]
            hHigh = (2 * fmax / sample_rate) * np.sinc(2 * fmax * hsupp.numpy() / sample_rate)
            hLow = (2 * fmin / sample_rate) * np.sinc(2 * fmin * hsupp.numpy() / sample_rate)
            band_pass[i] = Tensor(np.hamming(kernel_size)) * Tensor(hHigh - hLow)
        self.band_pass = band_pass

    def forward(self, x, mask=False):
        filters = self.band_pass.clone().to(x.device)
        if mask:
            A = int(np.random.uniform(0, 20))
            A0 = random.randint(0, filters.shape[0] - A)
            filters[A0:A0 + A, :] = 0
        return F.conv1d(x, filters.view(self.out_channels, 1, self.kernel_size), stride=1, padding=0)


class _ResidualBlock(nn.Module):
    def __init__(self, nb_filts, first=False):
        super().__init__()
        self.first = first
        if not first:
            self.bn1 = nn.BatchNorm2d(nb_filts[0])
        self.conv1 = nn.Conv2d(nb_filts[0], nb_filts[1], kernel_size=(2, 3), padding=(1, 1))
        self.selu = nn.SELU(inplace=True)
        self.bn2 = nn.BatchNorm2d(nb_filts[1])
        self.conv2 = nn.Conv2d(nb_filts[1], nb_filts[1], kernel_size=(2, 3), padding=(0, 1))
        if nb_filts[0] != nb_filts[1]:
            self.downsample = True
            self.conv_downsample = nn.Conv2d(nb_filts[0], nb_filts[1], kernel_size=(1, 3), padding=(0, 1))
        else:
            self.downsample = False
        self.mp = nn.MaxPool2d((1, 3))

    def forward(self, x):
        identity = x
        out = x if self.first else self.selu(self.bn1(x))
        out = self.conv1(out)
        out = self.selu(self.bn2(out))
        out = self.conv2(out)
        if self.downsample:
            identity = self.conv_downsample(identity)
        return self.mp(out + identity)


class AASIST(nn.Module):
    """AASIST: Audio Anti-Spoofing using Integrated Spectro-Temporal Graph
    Attention Networks.  Input: raw waveform (B, nb_samp).
    Output: (last_hidden, logits) where logits shape is (B, 2) —
    index 0 = bonafide, index 1 = spoof."""

    name = "aasist"
    architecture = "AASIST — Spectro-Temporal Graph Attention Network"
    NB_SAMP = 64600  # ~4 s at 16 kHz, fixed input length used during training

    # Default config matching the released AASIST.pth checkpoint
    DEFAULT_CONFIG = {
        "first_conv": 128,
        "filts": [70, [1, 32], [32, 32], [32, 64], [64, 64]],
        "gat_dims": [64, 32],
        "pool_ratios": [0.5, 0.7, 0.5, 0.5],
        "temperatures": [2.0, 2.0, 100.0, 100.0],
    }

    def __init__(self, d_args: dict | None = None):
        super().__init__()
        d = d_args or self.DEFAULT_CONFIG
        filts = d["filts"]
        gat_dims = d["gat_dims"]
        pool_ratios = d["pool_ratios"]
        temps = d["temperatures"]

        self.conv_time = _SincConv(out_channels=filts[0], kernel_size=d["first_conv"])
        self.first_bn = nn.BatchNorm2d(1)
        self.drop = nn.Dropout(0.5, inplace=True)
        self.drop_way = nn.Dropout(0.2, inplace=True)
        self.selu = nn.SELU(inplace=True)

        # Each block is wrapped in its own nn.Sequential to match the original
        # clovaai checkpoint key structure: encoder.N.0.<param>
        self.encoder = nn.Sequential(
            nn.Sequential(_ResidualBlock(filts[1], first=True)),
            nn.Sequential(_ResidualBlock(filts[2])),
            nn.Sequential(_ResidualBlock(filts[3])),
            nn.Sequential(_ResidualBlock(filts[4])),
            nn.Sequential(_ResidualBlock(filts[4])),
            nn.Sequential(_ResidualBlock(filts[4])),
        )

        self.pos_S = nn.Parameter(torch.randn(1, 23, filts[-1][-1]))
        self.master1 = nn.Parameter(torch.randn(1, 1, gat_dims[0]))
        self.master2 = nn.Parameter(torch.randn(1, 1, gat_dims[0]))

        self.GAT_layer_S = _GraphAttentionLayer(filts[-1][-1], gat_dims[0], temperature=temps[0])
        self.GAT_layer_T = _GraphAttentionLayer(filts[-1][-1], gat_dims[0], temperature=temps[1])

        self.HtrgGAT_layer_ST11 = _HtrgGraphAttentionLayer(gat_dims[0], gat_dims[1], temperature=temps[2])
        self.HtrgGAT_layer_ST12 = _HtrgGraphAttentionLayer(gat_dims[1], gat_dims[1], temperature=temps[2])
        self.HtrgGAT_layer_ST21 = _HtrgGraphAttentionLayer(gat_dims[0], gat_dims[1], temperature=temps[2])
        self.HtrgGAT_layer_ST22 = _HtrgGraphAttentionLayer(gat_dims[1], gat_dims[1], temperature=temps[2])

        self.pool_S = _GraphPool(pool_ratios[0], gat_dims[0], 0.3)
        self.pool_T = _GraphPool(pool_ratios[1], gat_dims[0], 0.3)
        self.pool_hS1 = _GraphPool(pool_ratios[2], gat_dims[1], 0.3)
        self.pool_hT1 = _GraphPool(pool_ratios[2], gat_dims[1], 0.3)
        self.pool_hS2 = _GraphPool(pool_ratios[2], gat_dims[1], 0.3)
        self.pool_hT2 = _GraphPool(pool_ratios[2], gat_dims[1], 0.3)

        self.out_layer = nn.Linear(5 * gat_dims[1], 2)

    def forward(self, x: Tensor, Freq_aug: bool = False):
        # x: (B, nb_samp)
        x = self.conv_time(x.unsqueeze(1), mask=Freq_aug)
        x = F.max_pool2d(torch.abs(x.unsqueeze(1)), (3, 3))
        x = self.selu(self.first_bn(x))

        e = self.encoder(x)  # (B, C, F, T)

        e_S, _ = torch.max(torch.abs(e), dim=3)
        e_S = e_S.transpose(1, 2) + self.pos_S
        gat_S = self.GAT_layer_S(e_S)
        out_S = self.pool_S(gat_S)

        e_T, _ = torch.max(torch.abs(e), dim=2)
        e_T = e_T.transpose(1, 2)
        gat_T = self.GAT_layer_T(e_T)
        out_T = self.pool_T(gat_T)

        master1 = self.master1.expand(x.size(0), -1, -1)
        master2 = self.master2.expand(x.size(0), -1, -1)

        out_T1, out_S1, master1 = self.HtrgGAT_layer_ST11(out_T, out_S, master=master1)
        out_S1 = self.pool_hS1(out_S1)
        out_T1 = self.pool_hT1(out_T1)
        out_T_a, out_S_a, master_a = self.HtrgGAT_layer_ST12(out_T1, out_S1, master=master1)
        out_T1, out_S1, master1 = out_T1 + out_T_a, out_S1 + out_S_a, master1 + master_a

        out_T2, out_S2, master2 = self.HtrgGAT_layer_ST21(out_T, out_S, master=master2)
        out_S2 = self.pool_hS2(out_S2)
        out_T2 = self.pool_hT2(out_T2)
        out_T_a, out_S_a, master_a = self.HtrgGAT_layer_ST22(out_T2, out_S2, master=master2)
        out_T2, out_S2, master2 = out_T2 + out_T_a, out_S2 + out_S_a, master2 + master_a

        out_T1 = self.drop_way(out_T1)
        out_T2 = self.drop_way(out_T2)
        out_S1 = self.drop_way(out_S1)
        out_S2 = self.drop_way(out_S2)
        master1 = self.drop_way(master1)
        master2 = self.drop_way(master2)

        out_T = torch.max(out_T1, out_T2)
        out_S = torch.max(out_S1, out_S2)
        master = torch.max(master1, master2)

        T_max, _ = torch.max(torch.abs(out_T), dim=1)
        T_avg = torch.mean(out_T, dim=1)
        S_max, _ = torch.max(torch.abs(out_S), dim=1)
        S_avg = torch.mean(out_S, dim=1)

        last_hidden = self.drop(torch.cat([T_max, T_avg, S_max, S_avg, master.squeeze(1)], dim=1))
        return last_hidden, self.out_layer(last_hidden)
