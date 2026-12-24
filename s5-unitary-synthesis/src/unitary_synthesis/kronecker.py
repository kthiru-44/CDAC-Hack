"""Rank-1 SVD Kronecker factorization for L in SU(2) x SU(2)."""

from __future__ import annotations

import numpy as np


def factor_su2_kron(local_u4: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Factor L = exp(i * phase) * (A x B) into (A, B, phase) with A, B in SU(2)."""
    raise NotImplementedError("Sprint 2 (Lead C): implement Van Loan-Pitsianis rank-1 SVD Kronecker factoring")
