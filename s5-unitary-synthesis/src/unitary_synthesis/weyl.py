"""Weyl chamber canonicalization and optimal 0/1/2/3-CNOT gate-count classification."""

from __future__ import annotations

# Tolerance for checking whether a Weyl coordinate sits on a chamber face or vertex.
WEYL_TOL = 1e-9


def classify_cnot_count(cx: float, cy: float, cz: float, *, tol: float = WEYL_TOL) -> int:
    """Return minimal CNOT count in {0, 1, 2, 3} for canonical Weyl coordinates (cx, cy, cz)."""
    raise NotImplementedError("Sprint 3 (Lead D): implement Weyl chamber 0/1/2/3-CNOT classification")
