"""Extensive Sprint 1 tests: validation, metrics, circuit sim, Haar sampling, and 1Q ZYZ."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pytest

from unitary_synthesis import circuit, gates, haar, metrics, validation, zyz

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "test_cases" / "haar_1q_1000.npz"


@pytest.mark.parametrize(
    "bad_input",
    [
        None,
        42,
        np.empty((0, 0)),
        np.array([[True, False], [False, True]]),
        np.array([1.0, 0.0]),
        np.zeros((2, 2, 2)),
        np.zeros((2, 3)),
        np.eye(1),
        np.eye(3),
        np.eye(5),
        np.eye(6),
        np.eye(8),
        np.eye(16),
        np.zeros((2, 2)),
        1.0001 * gates.I2,
        0.9999 * gates.I4,
        np.array([[1.0, 1.0], [1.0, 1.0]]),
        gates.I4 + 1e-4 * np.ones((4, 4)),
        np.array([[np.nan, 0.0], [0.0, 1.0]]),
        np.array([[np.inf, 0.0], [0.0, 1.0]]),
        np.array([[1.0 + 1j * np.nan, 0.0], [0.0, 1.0]]),
        [["a", "b"], ["c", "d"]],
    ],
)
def test_validate_unitary_rejects_invalid_inputs(bad_input: object) -> None:
    with pytest.raises(ValueError):
        validation.validate_unitary(bad_input)


def test_validate_unitary_stage2_message_and_tolerance_boundary() -> None:
    with pytest.raises(ValueError, match="Stage 2"):
        validation.validate_unitary(np.eye(8))
    with pytest.raises(ValueError, match="non-negative"):
        validation.validate_unitary(gates.I2, atol=-1e-12)
    # Perturbation pushing ||U^H U - I||_F just above atol must fail.
    slightly_bad = gates.I2 + np.array([[1e-9, 0.0], [0.0, 0.0]])
    with pytest.raises(ValueError, match="not unitary"):
        validation.validate_unitary(slightly_bad, atol=1e-10)


def test_validate_unitary_accepts_valid_inputs_and_copies() -> None:
    raw_list = [[0, 1], [1, 0]]
    assert validation.validate_unitary(raw_list).dtype == np.complex128
    assert validation.validate_unitary(np.eye(2, dtype=np.float32)).dtype == np.complex128
    for mat in (gates.I2, gates.H, gates.X, gates.T, np.exp(0.77j) * gates.S, gates.CNOT, gates.SWAP):
        out = validation.validate_unitary(mat)
        assert out.dtype == np.complex128
        assert out.shape == mat.shape
    # Mutating the validated output must not alter the caller's matrix.
    src = gates.H.copy()
    validated = validation.validate_unitary(src)
    validated[0, 0] = 99.0
    assert np.allclose(src, gates.H)


def test_metrics_phase_invariance_symmetry_and_edge_cases() -> None:
    with pytest.raises(ValueError, match="Shape mismatch"):
        metrics.phase_aligned_frobenius_error(gates.I2, gates.I4)

    phases = np.linspace(-np.pi, np.pi, 20)
    for mat in (gates.I2, gates.X, gates.Y, gates.Z, gates.H, gates.S, gates.T, gates.CNOT, gates.CZ, gates.SWAP):
        for phi in phases:
            shifted = np.exp(1j * phi) * mat
            assert metrics.phase_aligned_frobenius_error(mat, shifted) < 1e-14

    # Orthogonal pair (I2 vs X) has zero trace overlap and exact Frobenius distance 2.0.
    assert np.isclose(metrics.optimal_global_phase(gates.I2, gates.X), 0.0)
    assert np.isclose(metrics.phase_aligned_frobenius_error(gates.I2, gates.X), 2.0)

    # Symmetry check and closed-form distance for Ry(eps) vs I2.
    eps = 0.25
    u = gates.ry(eps)
    err_ab = metrics.phase_aligned_frobenius_error(gates.I2, u)
    err_ba = metrics.phase_aligned_frobenius_error(u, gates.I2)
    assert np.isclose(err_ab, err_ba, atol=1e-14)
    assert np.isclose(err_ab, 2.0 * np.sqrt(2.0) * np.sin(eps / 4.0), atol=1e-14)


def test_circuit_simulation_identities_and_error_checks() -> None:
    empty = circuit.Circuit(num_qubits=1, global_phase=0.5, ops=[])
    assert np.allclose(empty.to_unitary(), np.exp(0.5j) * gates.I2, atol=1e-15)

    # Lowercase names and CZ -> CNOT conjugation identity.
    cnot_from_cz = circuit.Circuit(
        num_qubits=2,
        ops=[
            circuit.GateOp("h", (1,)),
            circuit.GateOp("cz", (0, 1)),
            circuit.GateOp("h", (1,)),
        ],
    )
    assert cnot_from_cz.cnot_count() == 0
    assert metrics.phase_aligned_frobenius_error(gates.CNOT, cnot_from_cz.to_unitary()) < 1e-14

    # Reversed CNOT(1, 0) equals (H x H) CNOT(0, 1) (H x H).
    cnot_rev = circuit.Circuit(
        num_qubits=2,
        ops=[
            circuit.GateOp("H", (0,)),
            circuit.GateOp("H", (1,)),
            circuit.GateOp("CNOT", (0, 1)),
            circuit.GateOp("H", (0,)),
            circuit.GateOp("H", (1,)),
        ],
    )
    assert metrics.phase_aligned_frobenius_error(gates.CNOT_10, cnot_rev.to_unitary()) < 1e-14

    # Standard 3-CNOT SWAP identity.
    swap_c = circuit.Circuit(
        num_qubits=2,
        ops=[
            circuit.GateOp("CNOT", (0, 1)),
            circuit.GateOp("CX", (1, 0)),
            circuit.GateOp("CNOT", (0, 1)),
        ],
    )
    assert swap_c.cnot_count() == 3
    assert metrics.phase_aligned_frobenius_error(gates.SWAP, swap_c.to_unitary()) < 1e-14

    # Error handling for invalid circuit specs.
    with pytest.raises(ValueError):
        circuit.Circuit(num_qubits=3).to_unitary()
    with pytest.raises(ValueError):
        circuit.Circuit(num_qubits=1, ops=[circuit.GateOp("X", (1,))]).to_unitary()
    with pytest.raises(ValueError):
        circuit.Circuit(num_qubits=2, ops=[circuit.GateOp("CNOT", (0, 0))]).to_unitary()
    with pytest.raises(ValueError):
        circuit.Circuit(num_qubits=1, ops=[circuit.GateOp("RZ", (0,), ())]).to_unitary()
    with pytest.raises(ValueError):
        circuit.Circuit(num_qubits=1, ops=[circuit.GateOp("NOPE", (0,))]).to_unitary()


def test_haar_sampler_validity_determinism_and_isotropy() -> None:
    with pytest.raises(ValueError):
        haar.haar_random_unitary(0, np.random.default_rng(1))
    with pytest.raises(ValueError):
        haar.generate_haar_batch(2, -1, seed=1)

    empty = haar.generate_haar_batch(2, 0, seed=1)
    assert empty.shape == (0, 2, 2)

    for dim in (1, 2, 4, 8):
        u = haar.haar_random_unitary(dim, np.random.default_rng(100 + dim))
        assert np.linalg.norm(u.conj().T @ u - np.eye(dim), ord="fro") < 1e-13

    b1 = haar.generate_haar_batch(2, 50, seed=42)
    b2 = haar.generate_haar_batch(2, 50, seed=42)
    b3 = haar.generate_haar_batch(2, 50, seed=43)
    assert np.array_equal(b1, b2)
    assert not np.allclose(b1, b3)

    # First- and second-moment Haar sanity check: E[U_ij] = 0, E[|Tr(U)|^2] = 1 for U(d).
    for dim in (2, 4):
        batch = haar.generate_haar_batch(dim, 1000, seed=900 + dim)
        mean_entry = np.max(np.abs(np.mean(batch, axis=0)))
        mean_tr_sq = float(np.mean(np.abs(np.trace(batch, axis1=1, axis2=2)) ** 2))
        assert mean_entry < 0.1
        assert 0.75 < mean_tr_sq < 1.25


def test_zyz_rejects_wrong_shape_and_non_unitary() -> None:
    with pytest.raises(ValueError, match="2x2"):
        zyz.decompose_zyz(gates.CNOT)
    with pytest.raises(ValueError, match="not unitary"):
        zyz.decompose_zyz(2.0 * gates.I2)


@pytest.mark.parametrize(
    "target",
    [
        gates.I2,
        -gates.I2,
        1j * gates.I2,
        gates.X,
        -gates.X,
        gates.Y,
        -gates.Y,
        gates.Z,
        -gates.Z,
        gates.H,
        gates.S,
        gates.T,
        np.exp(-2.1j) * gates.I2,
        gates.ry(5e-4),
        gates.ry(1e-7),
        gates.ry(1e-12),
        gates.ry(np.pi - 5e-4),
        gates.ry(np.pi - 1e-12),
        gates.ry(np.pi),
        gates.rz(1e-14),
        gates.rz(np.pi),
        gates.rz(0.3) @ gates.ry(1e-5) @ gates.rz(-0.7),
        # Branch-cut determinants near -1, +i, and -i.
        np.exp(0.5j * np.pi) * gates.I2,
        np.exp(-0.5j * np.pi) * gates.I2,
        np.exp(1j * (np.pi - 1e-15)) * gates.Z,
        np.exp(1j * (-np.pi + 1e-15)) * gates.Z,
    ],
)
def test_zyz_named_and_degenerate_cases(target: np.ndarray) -> None:
    alpha, beta, gamma, delta = zyz.decompose_zyz(target)
    direct = np.exp(1j * alpha) * (gates.rz(beta) @ gates.ry(gamma) @ gates.rz(delta))
    assert np.linalg.norm(target - direct, ord="fro") < 1e-11
    c = zyz.synthesize_single_qubit(target)
    assert metrics.phase_aligned_frobenius_error(target, c.to_unitary()) < 1e-11


def test_zyz_log_sweep_across_gimbal_boundaries() -> None:
    gammas = [
        0.0,
        1e-16,
        1e-14,
        1e-13,
        5e-13,
        1e-12,
        2e-12,
        5e-12,
        1e-11,
        1e-10,
        1e-8,
        1e-6,
        5e-4,
        1e-2,
        np.pi / 4.0,
        np.pi / 2.0,
        3.0 * np.pi / 4.0,
        np.pi - 1e-2,
        np.pi - 5e-4,
        np.pi - 1e-6,
        np.pi - 1e-8,
        np.pi - 1e-10,
        np.pi - 1e-12,
        np.pi - 1e-14,
        np.pi,
    ]
    for gamma in gammas:
        target = np.exp(0.37j) * (gates.rz(1.13) @ gates.ry(gamma) @ gates.rz(-0.82))
        alpha, beta, g, delta = zyz.decompose_zyz(target)
        direct = np.exp(1j * alpha) * (gates.rz(beta) @ gates.ry(g) @ gates.rz(delta))
        assert np.linalg.norm(target - direct, ord="fro") < 1e-11
        c = zyz.synthesize_single_qubit(target)
        assert len(c.ops) <= 3
        assert metrics.phase_aligned_frobenius_error(target, c.to_unitary()) < 1e-11


def test_zyz_pruned_gate_counts() -> None:
    assert len(zyz.synthesize_single_qubit(gates.I2).ops) == 0
    assert len(zyz.synthesize_single_qubit(gates.Z).ops) == 1
    assert len(zyz.synthesize_single_qubit(gates.S).ops) == 1
    assert len(zyz.synthesize_single_qubit(gates.T).ops) == 1
    assert len(zyz.synthesize_single_qubit(gates.H).ops) == 2
    generic = gates.rz(0.4) @ gates.ry(1.1) @ gates.rz(-0.9)
    assert len(zyz.synthesize_single_qubit(generic).ops) <= 3


def test_zyz_fixed_1000_and_fresh_5000_haar_unitaries() -> None:
    assert DATA_PATH.exists(), f"Missing fixed test dataset at {DATA_PATH}"
    fixed = np.load(DATA_PATH)["unitaries"]
    assert fixed.shape == (1000, 2, 2)
    max_fixed = max(
        metrics.phase_aligned_frobenius_error(u, zyz.synthesize_single_qubit(u).to_unitary())
        for u in fixed
    )
    assert max_fixed < 1e-13

    fresh = haar.generate_haar_batch(2, 5000, seed=1337)
    max_fresh = max(
        metrics.phase_aligned_frobenius_error(u, zyz.synthesize_single_qubit(u).to_unitary())
        for u in fresh
    )
    assert max_fresh < 1e-13
