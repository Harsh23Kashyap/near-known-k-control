"""EMaC (Chen and Chi 2013), noisy form: minimize ||E(Z)||_* subject to ||P_Omega(Z - X)||_F <= delta.

E(Z) is the two-fold block Hankel enhancement with pencil sizes M // 2 + 1 and N // 2 + 1, the same
sizes as block_hankel in the released utils.py. The paper solved it with CVX in MATLAB; here CVXPY
with SCS is used. delta is the expected noise norm on the observed entries, sigma_n * sqrt(|Omega|).
"""
import cvxpy as cp
import numpy as np
import scipy.sparse as sp


def enhancement_matrix(m, n):
    """Sparse 0/1 map from vec(Z) (row-major) to vec(E(Z)) (row-major), with E's shape."""
    p1, p2 = m // 2 + 1, n // 2 + 1
    q1, q2 = m - p1 + 1, n - p2 + 1
    rows, cols = [], []
    for l in range(p1):
        for mm in range(q1):
            src_row = l + mm
            for a in range(p2):
                for b in range(q2):
                    e_r, e_c = l * p2 + a, mm * q2 + b
                    rows.append(e_r * (q1 * q2) + e_c)
                    cols.append(src_row * n + a + b)
    shape = (p1 * p2, q1 * q2)
    return sp.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(shape[0] * shape[1], m * n)), shape


def fit_emac(obs_full, pattern_idx, sigma_n, eps=1e-3, max_iters=3000):
    X = np.asarray(obs_full)
    m, n = X.shape
    s = np.asarray(pattern_idx)
    mask = np.zeros((m, n), dtype=bool)
    mask[np.ix_(s, s)] = True
    P, shape = enhancement_matrix(m, n)
    z = cp.Variable(m * n, complex=True)
    E = cp.reshape(P @ z, shape, order="C")
    flat_mask = np.flatnonzero(mask.ravel())
    delta = sigma_n * np.sqrt(len(flat_mask))
    prob = cp.Problem(cp.Minimize(cp.normNuc(E)), [cp.norm(z[flat_mask] - X.ravel()[flat_mask], 2) <= delta])
    prob.solve(solver=cp.SCS, eps_abs=eps, eps_rel=eps, max_iters=max_iters)
    return np.asarray(z.value).reshape(m, n), prob.status
