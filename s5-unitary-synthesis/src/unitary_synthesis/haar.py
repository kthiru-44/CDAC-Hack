"""Deterministic Haar-random unitary matrix sampling (Mezzadri 2007)."""

from __future__ import annotations

import numpy as np


def haar_random_unitary(dim: int, rng: np.random.Generator) -> np.ndarray:
    """Sample a dim x dim Haar-uniform unitary using QR with diagonal phase correction."""
    if dim < 1:
        raise ValueError(f"Dimension must be >= 1, got {dim}.")
    # Complex Ginibre matrix with i.i.d. circular complex normal entries.
    z = (rng.standard_normal((dim, dim)) + 1j * rng.standard_normal((dim, dim))) / np.sqrt(2.0)
    q, r = np.linalg.qr(z)
    diag = np.diag(r)
    abs_diag = np.abs(diag)
    # Normalize diagonal phases of R so Q is strictly Haar-invariant (Mezzadri 2007).
    phases = np.where(abs_diag > 0.0, diag / np.where(abs_diag > 0.0, abs_diag, 1.0), 1.0)
    return q * phases[np.newaxis, :]


def generate_haar_batch(dim: int, count: int, seed: int) -> np.ndarray:
    """Return a deterministic (count, dim, dim) batch of Haar-random unitaries."""
    if count < 0:
        raise ValueError(f"Sample count must be non-negative, got {count}.")
    rng = np.random.default_rng(seed)
    if count == 0:
        return np.empty((0, dim, dim), dtype=np.complex128)
    return np.stack([haar_random_unitary(dim, rng) for _ in range(count)], axis=0)
