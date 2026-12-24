"""Input validation for 1-qubit (2x2) and 2-qubit (4x4) unitary matrices."""

from __future__ import annotations

import numpy as np

UNITARY_ATOL = 1e-10


def validate_unitary(matrix: object, *, atol: float = UNITARY_ATOL) -> np.ndarray:
    """Validate and return a complex128 unitary matrix of shape (2, 2) or (4, 4).

    Rejects non-numeric, non-2D, non-square, wrong-sized, non-finite, and non-unitary
    matrices. Accepts arbitrary global phases (det(U) need not equal 1).
    """
    # Reject negative tolerances before checking matrix unitarity.
    if atol < 0.0:
        raise ValueError(f"Unitarity tolerance must be non-negative, got {atol}.")

    # Convert input and reject non-numeric types (strings, objects, booleans).
    arr = np.asarray(matrix)
    if arr.dtype.kind not in ("i", "u", "f", "c"):
        raise ValueError(f"Expected a numeric matrix, got dtype '{arr.dtype}'.")
    if arr.ndim != 2:
        raise ValueError(f"Expected a 2D matrix, got {arr.ndim}D array with shape {arr.shape}.")

    # Enforce square matrices of size 2x2 (1 qubit) or 4x4 (2 qubits).
    rows, cols = arr.shape
    if rows != cols:
        raise ValueError(f"Expected a square matrix, got shape {rows}x{cols}.")
    if rows not in (2, 4):
        # Distinguish larger power-of-two Stage 2 inputs from invalid sizes.
        if rows >= 8 and (rows & (rows - 1)) == 0:
            raise ValueError(
                f"Unsupported unitary size {rows}x{cols}: Stage 1 supports 2x2 and 4x4; n-qubit synthesis is Stage 2."
            )
        raise ValueError(f"Invalid matrix size {rows}x{cols}: expected 2x2 or 4x4.")

    # Copy into complex128 so caller mutations cannot corrupt validated data.
    u = np.array(arr, dtype=np.complex128, copy=True)
    if not np.all(np.isfinite(u)):
        raise ValueError("Matrix contains NaN or Inf entries.")

    # Check U^H U = I in Frobenius norm; do not require det(U) = 1 since U(d) allows global phase.
    identity = np.eye(rows, dtype=np.complex128)
    unitarity_err = float(np.linalg.norm(u.conj().T @ u - identity, ord="fro"))
    if unitarity_err > atol:
        raise ValueError(f"Matrix is not unitary: ||U^H U - I||_F = {unitarity_err:.3e} > {atol:.3e}.")

    return u
