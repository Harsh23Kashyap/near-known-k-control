"""K-informed parametric control: fit K 2D complex exponentials to the observed samples, then resynthesize.

It receives exactly what NEAR receives (the observed rows and columns of one noisy snapshot, the
sampling pattern and the number of targets K) and returns the full-grid response. The fit is the
least-squares (Gaussian maximum-likelihood) criterion over the K spatial-frequency pairs with the
amplitudes solved linearly, started by greedy periodogram peaks and refined by cyclic
re-estimation of one component at a time (RELAX, Li and Stoica 1996) and joint Levenberg-Marquardt.
"""
import numpy as np
from scipy.optimize import least_squares

FFT_SIZE = 512


def _design(alpha, beta, rows, cols):
    return np.exp(1j * (np.outer(rows, beta) + np.outer(cols, alpha)))


def _amplitudes(z, alpha, beta, rows, cols):
    A = _design(alpha, beta, rows, cols)
    amp, *_ = np.linalg.lstsq(A, z, rcond=None)
    return amp, z - A @ amp


def _peak(resid, rows, cols, grid):
    zero_filled = np.zeros((grid, grid), dtype=complex)
    zero_filled[rows, cols] = resid
    spec = np.abs(np.fft.fft2(zero_filled, s=(FFT_SIZE, FFT_SIZE)))
    p, q = np.unravel_index(np.argmax(spec), spec.shape)
    wrap = lambda w: (w + np.pi) % (2 * np.pi) - np.pi
    return wrap(2 * np.pi * q / FFT_SIZE), wrap(2 * np.pi * p / FFT_SIZE)


def _refine(z, alpha, beta, rows, cols):
    k = len(alpha)

    def res(theta):
        _, r = _amplitudes(z, theta[:k], theta[k:], rows, cols)
        return np.concatenate([r.real, r.imag])

    sol = least_squares(res, np.concatenate([alpha, beta]), method="lm", xtol=1e-12, ftol=1e-12, max_nfev=2000)
    return sol.x[:k], sol.x[k:]


def _cost(z, alpha, beta, rows, cols):
    _, r = _amplitudes(z, alpha, beta, rows, cols)
    return float(np.vdot(r, r).real)


def fit_knls(obs, pattern_idx, n_targets, grid=20, cycles=5):
    """obs is the |S| x |S| observed block; returns (full-grid prediction, alpha, beta, amplitudes)."""
    s = np.asarray(pattern_idx)
    rr, cc = np.meshgrid(s, s, indexing="ij")
    rows, cols, z = rr.ravel(), cc.ravel(), np.asarray(obs).ravel()
    alpha, beta = np.zeros(0), np.zeros(0)
    for _ in range(n_targets):
        _, resid = _amplitudes(z, alpha, beta, rows, cols) if len(alpha) else (None, z)
        a, b = _peak(resid, rows, cols, grid)
        alpha, beta = _refine(z, np.append(alpha, a), np.append(beta, b), rows, cols)
    best = _cost(z, alpha, beta, rows, cols)
    for _ in range(cycles):
        improved = False
        for k in range(n_targets):
            keep = np.arange(n_targets) != k
            amp_o, _ = _amplitudes(z, alpha[keep], beta[keep], rows, cols)
            resid = z - _design(alpha[keep], beta[keep], rows, cols) @ amp_o
            a, b = _peak(resid, rows, cols, grid)
            cand_a, cand_b = alpha.copy(), beta.copy()
            cand_a[k], cand_b[k] = a, b
            cand_a, cand_b = _refine(z, cand_a, cand_b, rows, cols)
            cost = _cost(z, cand_a, cand_b, rows, cols)
            if cost < best * (1 - 1e-9):
                alpha, beta, best, improved = cand_a, cand_b, cost, True
        if not improved:
            break
    amp, _ = _amplitudes(z, alpha, beta, rows, cols)
    idx = np.arange(grid)
    full = np.einsum("k,kr,kc->rc", amp, np.exp(1j * np.outer(beta, idx)), np.exp(1j * np.outer(alpha, idx)))
    return full, alpha, beta, amp
