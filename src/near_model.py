# Adapted from https://github.com/J1mmyYu1/NEAR at commit 87138ec7624754c1f716b21a551b28fd898330ca
# (model.py and train.py). MIT License, Copyright (c) 2025 J1mmyYu1; full text in src/LICENSE-NEAR.
# Changes: the loss, schedule and encoding choices are arguments, the row and column regularizer
# is computed with unfold instead of a Python loop (same terms, checked in tests/test_near_model.py),
# and the fit takes an in-memory observation instead of a .mat file.
import math

import numpy as np
import torch
import torch.nn as nn


class INR(nn.Module):
    def __init__(self, in_features, hidden=256, layers=3, out_features=1):
        super().__init__()
        net = [nn.Linear(in_features, hidden), nn.ReLU()]
        for _ in range(layers - 1):
            net += [nn.Linear(hidden, hidden), nn.ReLU()]
        net.append(nn.Linear(hidden, out_features))
        self.net = nn.Sequential(*net)

    def forward(self, x):
        return self.net(x)


def pos_embed(u1, u2, n_freq, input_range="code", dtype=torch.float32):
    """NeRF encoding with frequencies 2^t * pi. "code": linspace(0, 1) as in train.py; "paper": (-1, 1]."""
    if input_range == "code":
        x = torch.linspace(0.0, 1.0, steps=u1, dtype=dtype)
        y = torch.linspace(0.0, 1.0, steps=u2, dtype=dtype)
    else:
        x = torch.linspace(-1.0, 1.0, steps=u1 + 1, dtype=dtype)[1:]
        y = torch.linspace(-1.0, 1.0, steps=u2 + 1, dtype=dtype)[1:]
    yy, xx = torch.meshgrid(y, x, indexing="ij")
    freq = (2.0 ** torch.arange(n_freq, dtype=dtype)) * math.pi
    xx = xx.unsqueeze(-1) * freq
    yy = yy.unsqueeze(-1) * freq
    pe = torch.stack([torch.sin(xx), torch.sin(yy), torch.cos(xx), torch.cos(yy)], dim=-1)
    return pe.flatten(-2)


def _penalty(residual, norm):
    return torch.abs(residual).sum() if norm == "l1" else (torch.abs(residual) ** 2).sum()


def low_rank_regularizer_loop(output, coeff1, coeff2, u1, u2, k_max, norm="l1"):
    """The released train.py regularizer, kept as the reference for the vectorized version."""
    reg = 0
    for i in range(u2):
        H = torch.cat([output[i, j:j + u1 - k_max].unsqueeze(1) for j in range(k_max)], dim=1)
        pred = output[i, k_max:u1].unsqueeze(1)
        reg += _penalty(pred - H @ coeff1, norm)
    for i in range(u1):
        H = torch.cat([output.T[i, j:j + u2 - k_max].unsqueeze(1) for j in range(k_max)], dim=1)
        pred = output.T[i, k_max:u2].unsqueeze(1)
        reg += _penalty(pred - H @ coeff2, norm)
    return reg


def low_rank_regularizer(output, coeff1, coeff2, k_max, norm="l1"):
    rows = output.unfold(1, k_max + 1, 1)
    cols = output.T.unfold(1, k_max + 1, 1)
    res_r = rows[..., k_max] - rows[..., :k_max] @ coeff1[:, 0]
    res_c = cols[..., k_max] - cols[..., :k_max] @ coeff2[:, 0]
    return _penalty(res_r, norm) + _penalty(res_c, norm)


def fit_near(obs_full, pattern_idx, k_max, seed, warmup_iter=5000, adapt_iter=25000, change_lr_iter=20000,
             lr_init=1e-4, lr_net=1e-3, lr_coeff=3e-3, lam=0.5, n_freq=10, hidden=256, layers=3,
             norm="l1", input_range="code", lr_decay=True, log_every=0):
    """Fit NEAR to the observed rows and columns of one snapshot.

    obs_full is a u2 x u1 complex array; only entries in pattern_idx x pattern_idx are read.
    Returns (prediction with the regularizer, warm-up prediction without it), both u2 x u1 complex.
    """
    torch.manual_seed(seed)
    X = torch.tensor(np.asarray(obs_full, dtype=np.complex128))
    u2, u1 = X.shape
    S = list(pattern_idx)
    target = X[S, :][:, S]
    pe = pos_embed(u2, u1, n_freq, input_range)

    def data_loss(out):
        return _penalty(out[S, :][:, S] - target, norm)

    net_re = INR(pe.shape[-1], hidden, layers)
    net_im = INR(pe.shape[-1], hidden, layers)
    opt = torch.optim.Adam([{"params": net_re.parameters(), "lr": lr_init},
                            {"params": net_im.parameters(), "lr": lr_init}], betas=(0.9, 0.999), weight_decay=1e-4)
    for it in range(1, warmup_iter + 1):
        out = torch.complex(net_re(pe), net_im(pe)).reshape(u2, u1)
        loss = data_loss(out)
        opt.zero_grad()
        loss.backward()
        opt.step()
        if log_every and not it % log_every:
            print(f"warmup {it} loss {loss.item():.6g}", flush=True)
    pred_warm = out.detach().numpy().astype(np.complex128)

    coeff1 = torch.zeros((k_max, 1), dtype=torch.complex64, requires_grad=True)
    coeff2 = torch.zeros((k_max, 1), dtype=torch.complex64, requires_grad=True)
    opt = torch.optim.Adam([{"params": net_re.parameters(), "lr": lr_net},
                            {"params": net_im.parameters(), "lr": lr_net},
                            {"params": [coeff1], "lr": lr_coeff},
                            {"params": [coeff2], "lr": lr_coeff}], betas=(0.9, 0.999), weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda step: 1.0 if (step < change_lr_iter or not lr_decay) else 0.1)
    for it in range(1, adapt_iter + 1):
        out = torch.complex(net_re(pe), net_im(pe)).reshape(u2, u1)
        loss = data_loss(out) + lam * low_rank_regularizer(out, coeff1, coeff2, k_max, norm)
        opt.zero_grad()
        loss.backward()
        opt.step()
        sched.step()
        if log_every and not it % log_every:
            print(f"adapt {it} loss {loss.item():.6g}", flush=True)
    return out.detach().numpy().astype(np.complex128), pred_warm
