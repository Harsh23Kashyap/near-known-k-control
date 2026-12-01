"""Scene generator and metrics for the NEAR simulation (paper Section 2, eq. 2, and Appendix C.1).

Y[r, c] = sum_k x_k exp(j*pi*(c*sin(phi_k)*cos(theta_k) + r*sin(phi_k)*sin(theta_k)))
on a 20 x 20 virtual grid at half-wavelength spacing; c is the x (Tx) index, r the y (Rx) index.
"""
import numpy as np

GRID = 20
PATTERNS = {
    "6x6": (0, 1, 2, 3, 11, 19),
    "8x8": (0, 1, 2, 3, 4, 9, 14, 19),
    "10x10": (0, 1, 2, 3, 4, 7, 10, 13, 16, 19),
}


def scene(seed, n_targets, snr_db, grid=GRID):
    """Return (clean Y, noisy full Z, angles in degrees, amplitudes).

    The geometry and amplitudes come from stream 0 of the seed and the unit noise from stream 1,
    so one seed gives the same scene at every SNR and only the noise scale changes.
    """
    geo = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, n_targets, 0])))
    az = geo.uniform(-60.0, 60.0, n_targets)
    el = geo.uniform(-60.0, 60.0, n_targets)
    amp = (geo.standard_normal(n_targets) + 1j * geo.standard_normal(n_targets)) / np.sqrt(2.0)
    noise_rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, n_targets, 1])))
    unit_noise = (noise_rng.standard_normal((grid, grid)) + 1j * noise_rng.standard_normal((grid, grid))) / np.sqrt(2.0)
    alpha, beta = spatial_freqs(az, el)
    clean = synthesize(amp, alpha, beta, grid)
    sigma_n = 10.0 ** (-snr_db / 20.0)
    return clean, clean + sigma_n * unit_noise, np.stack([az, el], axis=1), amp


def spatial_freqs(az_deg, el_deg):
    """Radians per grid step along columns (alpha) and rows (beta)."""
    th, ph = np.radians(az_deg), np.radians(el_deg)
    return np.pi * np.sin(ph) * np.cos(th), np.pi * np.sin(ph) * np.sin(th)


def synthesize(amp, alpha, beta, grid=GRID):
    idx = np.arange(grid)
    rows = np.exp(1j * np.outer(beta, idx))
    cols = np.exp(1j * np.outer(alpha, idx))
    return np.einsum("k,kr,kc->rc", np.asarray(amp), rows, cols)


def nrmse(pred, clean):
    return float(np.linalg.norm(pred - clean) / np.linalg.norm(clean))


def observed(noisy, pattern):
    s = np.asarray(PATTERNS[pattern])
    return noisy[np.ix_(s, s)]
