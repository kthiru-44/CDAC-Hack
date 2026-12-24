"""Lock-in tests for docs/CONVENTIONS.md (rotations, big-endian CNOT, Magic Basis)."""

from __future__ import annotations

import numpy as np

from unitary_synthesis import gates, magic_basis


def test_rotation_sign_and_su2_determinant() -> None:
    assert np.allclose(gates.rx(np.pi), -1j * gates.X, atol=1e-15)
    assert np.allclose(gates.ry(np.pi), -1j * gates.Y, atol=1e-15)
    assert np.allclose(gates.rz(np.pi), -1j * gates.Z, atol=1e-15)

    u = gates.rz(0.7) @ gates.ry(1.3) @ gates.rz(-0.4)
    assert np.allclose(u.conj().T @ u, gates.I2, atol=1e-15)
    assert np.isclose(np.linalg.det(u), 1.0 + 0.0j, atol=1e-15)


def test_big_endian_cnot_ordering() -> None:
    ket0 = np.array([1.0, 0.0], dtype=np.complex128)
    ket1 = np.array([0.0, 1.0], dtype=np.complex128)

    # |10> (q0=1, q1=0) flips to |11>; |01> (q0=0, q1=1) stays |01>.
    assert np.allclose(gates.CNOT @ np.kron(ket1, ket0), np.kron(ket1, ket1), atol=1e-15)
    assert np.allclose(gates.CNOT @ np.kron(ket0, ket1), np.kron(ket0, ket1), atol=1e-15)
    i2_h = np.kron(gates.I2, gates.H)
    assert np.allclose(i2_h @ gates.CZ @ i2_h, gates.CNOT, atol=1e-15)


def test_magic_basis_unitarity_and_pauli_diagonals() -> None:
    m = magic_basis.MAGIC_BASIS
    assert np.allclose(m.conj().T @ m, gates.I4, atol=1e-15)

    assert np.allclose(magic_basis.to_magic_basis(np.kron(gates.X, gates.X)), np.diag(magic_basis.MAGIC_XX_DIAG))
    assert np.allclose(magic_basis.to_magic_basis(np.kron(gates.Y, gates.Y)), np.diag(magic_basis.MAGIC_YY_DIAG))
    assert np.allclose(magic_basis.to_magic_basis(np.kron(gates.Z, gates.Z)), np.diag(magic_basis.MAGIC_ZZ_DIAG))


def test_local_su2_kron_maps_to_so4_in_magic_basis() -> None:
    a = gates.rz(0.7) @ gates.ry(1.3) @ gates.rz(-0.4)
    b = gates.rz(-1.1) @ gates.ry(0.9) @ gates.rz(2.2)

    ortho = magic_basis.to_magic_basis(np.kron(a, b))
    assert np.linalg.norm(ortho.imag) < 1e-14
    assert np.allclose(ortho.real.T @ ortho.real, np.eye(4), atol=1e-14)
    assert np.isclose(np.linalg.det(ortho.real), 1.0, atol=1e-14)
    assert np.allclose(magic_basis.from_magic_basis(ortho), np.kron(a, b), atol=1e-14)
