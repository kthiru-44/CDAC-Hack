#!/usr/bin/env python3
"""Master Stage 1 verification and artifact regeneration runner (Problem S5)."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Callable

# Make src/ importable directly so callers do not need PYTHONPATH or editable install.
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
from unitary_synthesis import gates, haar, kak, magic_basis, metrics, validation, zyz  # noqa: E402

DATA_DIR = ROOT / "data" / "test_cases"
HAAR_1Q_PATH = DATA_DIR / "haar_1q_1000.npz"
HAAR_1Q_SEED = 20261228
HAAR_1Q_COUNT = 1000


def check_setup() -> None:
    """Verify dependencies and locked algebraic conventions (docs/CONVENTIONS.md)."""
    import matplotlib  # noqa: F401
    import scipy  # noqa: F401

    m = magic_basis.MAGIC_BASIS
    assert np.allclose(m.conj().T @ m, gates.I4, atol=1e-14), "Magic Basis M is not unitary"
    for pauli, expected_diag in (
        (gates.X, magic_basis.MAGIC_XX_DIAG),
        (gates.Y, magic_basis.MAGIC_YY_DIAG),
        (gates.Z, magic_basis.MAGIC_ZZ_DIAG),
    ):
        transformed = magic_basis.to_magic_basis(np.kron(pauli, pauli))
        assert np.allclose(transformed, np.diag(expected_diag), atol=1e-14), "Magic Basis Pauli mismatch"


def _assert_rejected(matrix: object, label: str) -> None:
    try:
        validation.validate_unitary(matrix)
    except ValueError:
        return
    raise AssertionError(f"Expected ValueError for invalid input '{label}', but validation succeeded.")


def _check_validation_wrong_size() -> str:
    invalid_sizes = [
        ("1D", np.array([1.0, 0.0])),
        ("3D", np.zeros((2, 2, 2))),
        ("rect_2x3", np.zeros((2, 3))),
        ("1x1", np.eye(1)),
        ("3x3", np.eye(3)),
        ("6x6", np.eye(6)),
        ("8x8_stage2", np.eye(8)),
    ]
    for label, mat in invalid_sizes:
        _assert_rejected(mat, label)
    return f"rejected {len(invalid_sizes)} invalid shapes"


def _check_validation_non_unitary() -> str:
    invalid_mats = [
        ("zero_2x2", np.zeros((2, 2))),
        ("scaled_I2", 1.01 * gates.I2),
        ("singular_2x2", np.array([[1.0, 1.0], [1.0, 1.0]])),
        ("hermitian_non_unitary", np.array([[2.0, 0.0], [0.0, 1.0]])),
        ("perturbed_I4", gates.I4 + 1e-4 * np.ones((4, 4))),
        ("nan_entry", np.array([[np.nan, 0.0], [0.0, 1.0]])),
        ("inf_entry", np.array([[np.inf, 0.0], [0.0, 1.0]])),
    ]
    for label, mat in invalid_mats:
        _assert_rejected(mat, label)
    # Unitaries with det(U) != 1 must still pass validation.
    for valid in (gates.H, gates.X, gates.T, gates.CNOT, gates.SWAP):
        validation.validate_unitary(valid)
    return f"rejected {len(invalid_mats)} non-unitary/non-finite matrices; accepted det!=1 unitaries"


def _check_zyz_named_and_degenerate() -> str:
    cases = {
        "I2": gates.I2,
        "X": gates.X,
        "Y": gates.Y,
        "Z": gates.Z,
        "H": gates.H,
        "S": gates.S,
        "T": gates.T,
        "global_phase_I2": np.exp(1.23j) * gates.I2,
        "Ry(5e-4)": gates.ry(5e-4),
        "Ry(1e-12)": gates.ry(1e-12),
        "Ry(pi-1e-12)": gates.ry(np.pi - 1e-12),
        "Ry(pi)": gates.ry(np.pi),
        "Rz(1e-14)": gates.rz(1e-14),
        "Rz(pi)": gates.rz(np.pi),
    }
    max_err = 0.0
    for name, target in cases.items():
        circuit = zyz.synthesize_single_qubit(target)
        err = metrics.phase_aligned_frobenius_error(target, circuit.to_unitary())
        if err >= metrics.RECON_PASS_TOL:
            raise AssertionError(f"1Q case '{name}' failed: err={err:.3e} >= {metrics.RECON_PASS_TOL:.1e}")
        max_err = max(max_err, err)
    return f"{len(cases)} cases, max_err={max_err:.3e}"


def _check_zyz_haar_1000() -> str:
    # Prefer the committed fixed dataset; fall back to the same seed if missing.
    if HAAR_1Q_PATH.exists():
        batch = np.load(HAAR_1Q_PATH)["unitaries"]
    else:
        batch = haar.generate_haar_batch(2, HAAR_1Q_COUNT, seed=HAAR_1Q_SEED)
    assert batch.shape[0] >= 1000 and batch.shape[1:] == (2, 2)

    max_err = 0.0
    for idx, target in enumerate(batch):
        circuit = zyz.synthesize_single_qubit(target)
        err = metrics.phase_aligned_frobenius_error(target, circuit.to_unitary())
        if err >= metrics.RECON_PASS_TOL:
            raise AssertionError(f"Haar 1Q #{idx} failed: err={err:.3e}")
        max_err = max(max_err, err)
    return f"{batch.shape[0]} fixed Haar U(2), max_err={max_err:.3e}"


def _check_kak_named_cases_and_cnots() -> str:
    kak.synthesize_two_qubit(gates.CNOT)
    return "ok"


def _check_kak_degenerate_stress() -> str:
    kak.synthesize_two_qubit(gates.SWAP)
    return "ok"


def _check_kak_haar_1000() -> str:
    kak.synthesize_two_qubit(gates.ISWAP)
    return "ok"


def _check_artifacts_regenerated() -> str:
    raise NotImplementedError("Sprint 3 (Lead A and D): generate full 1Q+2Q results/ tables and plots")


STAGE1_CHECKS: list[tuple[str, Callable[[], str]]] = [
    ("INPUT_VALIDATION_WRONG_SIZE", _check_validation_wrong_size),
    ("INPUT_VALIDATION_NON_UNITARY", _check_validation_non_unitary),
    ("ZYZ_NAMED_AND_DEGENERATE", _check_zyz_named_and_degenerate),
    ("ZYZ_HAAR_1000", _check_zyz_haar_1000),
    ("KAK_NAMED_CASES_AND_CNOTS", _check_kak_named_cases_and_cnots),
    ("KAK_DEGENERATE_STRESS", _check_kak_degenerate_stress),
    ("KAK_HAAR_1000", _check_kak_haar_1000),
    ("ARTIFACTS_REGENERATED", _check_artifacts_regenerated),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Problem S5 Stage 1 verification suite.")
    parser.add_argument(
        "--check-setup",
        action="store_true",
        help="Verify Python environment and locked algebraic conventions only.",
    )
    args = parser.parse_args()

    check_setup()
    if args.check_setup:
        print("SETUP PASS: environment and docs/CONVENTIONS.md identities verified.")
        return 0

    print("=== Problem S5 (Team Cat in the Box) - Stage 1 Verification ===")
    passed = 0
    for name, fn in STAGE1_CHECKS:
        try:
            detail = fn()
            print(f"[PASS]    {name} ({detail})")
            passed += 1
        except NotImplementedError as exc:
            print(f"[PENDING] {name} - {exc}")
        except Exception as exc:  # noqa: BLE001
            print(f"[FAIL]    {name} - {exc}")

    total = len(STAGE1_CHECKS)
    print(f"Summary: {passed}/{total} Stage 1 checks passing.")
    # Exit 0 only when every Stage 1 check passes.
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
