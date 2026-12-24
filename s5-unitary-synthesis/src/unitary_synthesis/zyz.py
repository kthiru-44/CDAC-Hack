"""Single-qubit ZYZ Euler decomposition with gimbal-lock handling."""

from __future__ import annotations

import numpy as np

from unitary_synthesis.circuit import Circuit, GateOp
from unitary_synthesis.validation import validate_unitary

GIMBAL_TOL = 1e-12


def _wrap_pi_with_phase(angle: float) -> tuple[float, float]:
    """Wrap angle to (-pi, pi] and return (wrapped, alpha_shift) preserving Rz/Ry sign."""
    k = int(np.floor((angle + np.pi) / (2.0 * np.pi)))
    wrapped = float(angle - 2.0 * np.pi * k)
    if wrapped <= -np.pi:
        wrapped += 2.0 * np.pi
        k -= 1
    # Shifting a half-angle rotation by 2*pi*k multiplies the gate by (-1)^k = exp(i*pi*k).
    return wrapped, (float(np.pi) if (k % 2) != 0 else 0.0)


def decompose_zyz(u2: np.ndarray, *, tol: float = GIMBAL_TOL) -> tuple[float, float, float, float]:
    """Return (alpha, beta, gamma, delta) such that u2 = exp(i*alpha) Rz(beta) Ry(gamma) Rz(delta).

    Uses gamma = 2 * atan2(|v10|, |v00|) instead of arccos to keep machine precision near
    gamma = 0 and gamma = pi, and switches explicitly on |v10| < tol and |v00| < tol.
    """
    u = validate_unitary(u2)
    if u.shape != (2, 2):
        raise ValueError(f"decompose_zyz requires a 2x2 unitary, got {u.shape}.")

    # Factor out global phase exp(i*alpha) so V lies in SU(2) with det(V) = +1.
    det = complex(np.linalg.det(u))
    alpha = 0.5 * float(np.angle(det))
    v = np.exp(-1j * alpha) * u

    # Use atan2 instead of arccos to avoid losing half the mantissa bits near gamma = 0.
    abs_v00 = float(abs(v[0, 0]))
    abs_v10 = float(abs(v[1, 0]))
    gamma = 2.0 * float(np.arctan2(abs_v10, abs_v00))

    if abs_v10 < tol:
        # Gimbal lock at gamma = 0: V = Rz(beta + delta), so fix delta = 0.
        gamma = 0.0
        beta = -2.0 * float(np.angle(v[0, 0]))
        delta = 0.0
    elif abs_v00 < tol:
        # Gimbal lock at gamma = pi: only beta - delta is fixed, so fix delta = 0.
        gamma = float(np.pi)
        beta = 2.0 * float(np.angle(v[1, 0]))
        delta = 0.0
    else:
        # General case from V00 = exp(-i(beta+delta)/2)*cos(g/2), V10 = exp(i(beta-delta)/2)*sin(g/2).
        half_sum = -float(np.angle(v[0, 0]))
        half_diff = float(np.angle(v[1, 0]))
        beta = half_sum + half_diff
        delta = half_sum - half_diff

    # Wrap angles to (-pi, pi] while tracking any (-1) global phase flips.
    beta, shift_b = _wrap_pi_with_phase(beta)
    delta, shift_d = _wrap_pi_with_phase(delta)
    alpha, _ = _wrap_pi_with_phase(alpha + shift_b + shift_d)
    return alpha, beta, gamma, delta


def synthesize_single_qubit(
    u2: np.ndarray,
    *,
    tol: float = GIMBAL_TOL,
    prune_tol: float = GIMBAL_TOL,
) -> Circuit:
    """Validate and synthesize a 2x2 unitary into a 1-qubit ZYZ Circuit."""
    alpha, beta, gamma, delta = decompose_zyz(u2, tol=tol)
    ops: list[GateOp] = []
    # Time order on |psi>: Rz(delta) acts first, then Ry(gamma), then Rz(beta).
    if abs(delta) >= prune_tol:
        ops.append(GateOp("RZ", (0,), (delta,)))
    if abs(gamma) >= prune_tol:
        ops.append(GateOp("RY", (0,), (gamma,)))
    if abs(beta) >= prune_tol:
        ops.append(GateOp("RZ", (0,), (beta,)))
    return Circuit(num_qubits=1, global_phase=alpha, ops=ops)
