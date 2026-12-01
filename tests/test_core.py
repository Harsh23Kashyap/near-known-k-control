import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from emac import enhancement_matrix  # noqa: E402
from knls import fit_knls  # noqa: E402
from near_model import fit_near, low_rank_regularizer, low_rank_regularizer_loop, pos_embed  # noqa: E402
from near_sim import PATTERNS, nrmse, observed, scene, spatial_freqs, synthesize  # noqa: E402


def test_scene_is_reproducible_and_noise_scales_with_snr():
    c1, n1, a1, x1 = scene(5, 2, 20)
    c2, n2, a2, x2 = scene(5, 2, 20)
    assert np.array_equal(n1, n2) and np.array_equal(a1, a2)
    c3, n3, _, _ = scene(5, 2, 10)
    assert np.array_equal(c1, c3)
    assert np.allclose((n3 - c3), (n1 - c1) * 10 ** 0.5)


def test_synthesize_matches_eq2():
    amp = np.array([1 + 2j, -0.5j])
    az, el = np.array([10.0, -40.0]), np.array([25.0, 50.0])
    alpha, beta = spatial_freqs(az, el)
    Y = synthesize(amp, alpha, beta)
    r, c = 7, 13
    th, ph = np.radians(az), np.radians(el)
    expect = np.sum(amp * np.exp(1j * np.pi * (c * np.sin(ph) * np.cos(th) + r * np.sin(ph) * np.sin(th))))
    assert np.isclose(Y[r, c], expect)
    assert nrmse(Y, Y) == 0.0


def test_vectorized_regularizer_matches_released_loop():
    torch.manual_seed(0)
    out = (torch.randn(20, 20) + 1j * torch.randn(20, 20)).to(torch.complex64)
    for k in (1, 2, 4):
        c1 = (torch.randn(k, 1) + 1j * torch.randn(k, 1)).to(torch.complex64)
        c2 = (torch.randn(k, 1) + 1j * torch.randn(k, 1)).to(torch.complex64)
        for norm in ("l1", "l2"):
            a = low_rank_regularizer(out, c1, c2, k, norm)
            b = low_rank_regularizer_loop(out, c1, c2, 20, 20, k, norm)
            assert torch.isclose(a, b, rtol=1e-5)


def test_regularizer_vanishes_on_exact_k_exponentials():
    alpha, beta = np.array([0.7, -1.9]), np.array([-0.3, 2.2])
    Y = torch.tensor(synthesize(np.array([1.0, 0.6j]), alpha, beta), dtype=torch.complex64)
    z1, z2 = np.exp(1j * alpha), np.exp(1j * beta)
    # y[n+2] = (z_a + z_b) y[n+1] - z_a z_b y[n]
    m1 = torch.tensor([[-z1[0] * z1[1]], [z1[0] + z1[1]]], dtype=torch.complex64)
    m2 = torch.tensor([[-z2[0] * z2[1]], [z2[0] + z2[1]]], dtype=torch.complex64)
    assert low_rank_regularizer(Y, m1, m2, 2, "l1").item() < 1e-3


def test_pos_embed_ranges():
    pe = pos_embed(20, 20, 10, "code")
    assert pe.shape == (20, 20, 40)
    assert torch.isclose(pe[0, 0, 0], torch.tensor(0.0))
    pe_p = pos_embed(20, 20, 10, "paper")
    assert pe_p.shape == (20, 20, 40) and not torch.allclose(pe, pe_p)


def test_near_fit_runs_and_is_deterministic():
    _, noisy, _, _ = scene(3, 2, 20)
    a, wa = fit_near(noisy, PATTERNS["8x8"], 2, seed=3, warmup_iter=20, adapt_iter=20, change_lr_iter=10)
    b, wb = fit_near(noisy, PATTERNS["8x8"], 2, seed=3, warmup_iter=20, adapt_iter=20, change_lr_iter=10)
    assert a.shape == (20, 20) and np.array_equal(a, b) and np.array_equal(wa, wb)


def test_kmax4_paths_run():
    _, noisy, _, _ = scene(7, 2, 20)
    a, _ = fit_near(noisy, PATTERNS["8x8"], 4, seed=7, warmup_iter=10, adapt_iter=10, change_lr_iter=5)
    full, alpha, beta, amp = fit_knls(observed(noisy, "8x8"), PATTERNS["8x8"], 4)
    assert a.shape == full.shape == (20, 20) and len(alpha) == 4
    assert np.all(np.isfinite(full))


def test_knls_recovers_noiseless_scene():
    clean, _, _, _ = scene(7, 2, 20)
    full, *_ = fit_knls(observed(clean, "8x8"), PATTERNS["8x8"], 2)
    assert nrmse(full, clean) < 1e-6


def test_enhancement_matrix_is_two_level_hankel():
    rng = np.random.default_rng(0)
    Z = rng.standard_normal((20, 20)) + 1j * rng.standard_normal((20, 20))
    P, shape = enhancement_matrix(20, 20)
    E = (P @ Z.ravel()).reshape(shape)
    assert shape == (121, 100)
    for l, mm, a, b in ((0, 0, 0, 0), (3, 4, 5, 6), (10, 9, 10, 9)):
        assert E[l * 11 + a, mm * 10 + b] == Z[l + mm, a + b]
