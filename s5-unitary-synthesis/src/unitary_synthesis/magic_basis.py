"""Magic Basis M realizing the SU(2) x SU(2) <-> SO(4) isomorphism (docs/CONVENTIONS.md)."""

from __future__ import annotations

import numpy as np

# Entangling unitary whose columns are the Bell-like Magic Basis states.
MAGIC_BASIS = (1.0 / np.sqrt(2.0)) * np.array(
    [
        [1.0, 0.0, 0.0, 1.0j],
        [0.0, 1.0j, 1.0, 0.0],
        [0.0, 1.0j, -1.0, 0.0],
        [1.0, 0.0, 0.0, -1.0j],
    ],
    dtype=np.complex128,
)

# Exact real diagonals of M^H (P x P) M for P in {X, Y, Z}.
MAGIC_XX_DIAG = np.array([1.0, 1.0, -1.0, -1.0], dtype=np.float64)
MAGIC_YY_DIAG = np.array([-1.0, 1.0, -1.0, 1.0], dtype=np.float64)
MAGIC_ZZ_DIAG = np.array([1.0, -1.0, -1.0, 1.0], dtype=np.float64)


def to_magic_basis(u4: np.ndarray) -> np.ndarray:
    """Transform a 4x4 operator from computational basis into the Magic Basis: M^H U M."""
    return MAGIC_BASIS.conj().T @ u4 @ MAGIC_BASIS


def from_magic_basis(u_magic: np.ndarray) -> np.ndarray:
    """Transform a 4x4 operator from Magic Basis back to computational basis: M U_M M^H."""
    return MAGIC_BASIS @ u_magic @ MAGIC_BASIS.conj().T


def project_to_su4(u4: np.ndarray) -> tuple[np.ndarray, float]:
    """Return (u_su4, global_phase) such that u4 = exp(i * global_phase) * u_su4 and det(u_su4) = +1."""
    raise NotImplementedError("Sprint 2 (Lead C): implement det=+1 fourth-root global phase extraction")
