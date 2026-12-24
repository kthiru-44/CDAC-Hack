"""Canonical big-endian 1-qubit and 2-qubit gate matrices (see docs/CONVENTIONS.md)."""

from __future__ import annotations

import numpy as np

# Identity matrices for 1-qubit (2x2) and 2-qubit (4x4) spaces.
I2 = np.eye(2, dtype=np.complex128)
I4 = np.eye(4, dtype=np.complex128)

# Pauli X (bit flip), Y (bit and phase flip), and Z (phase flip).
X = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
Y = np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=np.complex128)
Z = np.array([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)

# Hadamard, phase (S = diag(1, i)), and T = diag(1, exp(i*pi/4)) gates.
H = (1.0 / np.sqrt(2.0)) * np.array([[1.0, 1.0], [1.0, -1.0]], dtype=np.complex128)
S = np.array([[1.0, 0.0], [0.0, 1.0j]], dtype=np.complex128)
T = np.array([[1.0, 0.0], [0.0, np.exp(0.25j * np.pi)]], dtype=np.complex128)

# Big-endian |q0 q1>: CNOT controls on q0 and targets q1.
CNOT = np.array(
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, 1.0, 0.0],
    ],
    dtype=np.complex128,
)

# Reversed CNOT: controls on q1 and targets q0.
CNOT_10 = np.array(
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ],
    dtype=np.complex128,
)

# Controlled-Z flips only the phase of |11>.
CZ = np.diag(np.array([1.0, 1.0, 1.0, -1.0], dtype=np.complex128))

# SWAP exchanges |01> and |10>.
SWAP = np.array(
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ],
    dtype=np.complex128,
)

# iSWAP exchanges |01> and |10> with an additional factor of i.
ISWAP = np.array(
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 1.0j, 0.0],
        [0.0, 1.0j, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ],
    dtype=np.complex128,
)


def rx(theta: float) -> np.ndarray:
    """Return Rx(theta) = exp(-i * theta/2 * X)."""
    # Half-angle comes from Bloch sphere geometry and SU(2) rotation formula.
    half = 0.5 * float(theta)
    c, s = np.cos(half), np.sin(half)
    return np.array([[c, -1.0j * s], [-1.0j * s, c]], dtype=np.complex128)


def ry(theta: float) -> np.ndarray:
    """Return Ry(theta) = exp(-i * theta/2 * Y)."""
    half = 0.5 * float(theta)
    c, s = np.cos(half), np.sin(half)
    return np.array([[c, -s], [s, c]], dtype=np.complex128)


def rz(theta: float) -> np.ndarray:
    """Return Rz(theta) = exp(-i * theta/2 * Z)."""
    half = 0.5 * float(theta)
    return np.array([[np.exp(-1.0j * half), 0.0], [0.0, np.exp(1.0j * half)]], dtype=np.complex128)
