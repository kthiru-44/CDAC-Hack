"""Global-phase-invariant unitary reconstruction metrics."""

from __future__ import annotations

import numpy as np

RECON_PASS_TOL = 1e-8


def optimal_global_phase(target: np.ndarray, reconstructed: np.ndarray) -> float:
    """Return phi* minimizing ||target - exp(i * phi) * reconstructed||_F."""
    # Hilbert-Schmidt inner product Tr(U_tilde^H U); stays ~d even for traceless gates.
    overlap = complex(np.trace(reconstructed.conj().T @ target))
    # Avoid division by zero / undefined angle when matrices are exactly orthogonal.
    if abs(overlap) == 0.0:
        return 0.0
    return float(np.angle(overlap))


def phase_aligned_frobenius_error(target: np.ndarray, reconstructed: np.ndarray) -> float:
    """Compute min_phi ||target - exp(i * phi) * reconstructed||_F."""
    t = np.asarray(target, dtype=np.complex128)
    r = np.asarray(reconstructed, dtype=np.complex128)
    if t.shape != r.shape:
        raise ValueError(f"Shape mismatch: target {t.shape} != reconstructed {r.shape}.")
    # Align global phase analytically, then measure Frobenius distance.
    phi = optimal_global_phase(t, r)
    return float(np.linalg.norm(t - np.exp(1j * phi) * r, ord="fro"))
