#!/usr/bin/env python3
"""Live demonstration CLI for synthesizing a 1-qubit or 2-qubit unitary matrix."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

# Make src/ importable directly so callers do not need PYTHONPATH or editable install.
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
from unitary_synthesis import gates, kak, metrics, validation, zyz  # noqa: E402

NAMED_GATES: dict[str, np.ndarray] = {
    "I2": gates.I2,
    "X": gates.X,
    "Y": gates.Y,
    "Z": gates.Z,
    "H": gates.H,
    "S": gates.S,
    "T": gates.T,
    "I4": gates.I4,
    "CNOT": gates.CNOT,
    "CZ": gates.CZ,
    "SWAP": gates.SWAP,
    "ISWAP": gates.ISWAP,
}


def _load_matrix(path: Path) -> np.ndarray:
    """Load a matrix from a .npy file or a JSON file (2D list or {real, imag} object)."""
    if path.suffix == ".npy":
        return np.load(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "real" in raw and "imag" in raw:
        return np.asarray(raw["real"], dtype=np.float64) + 1j * np.asarray(raw["imag"], dtype=np.float64)
    return np.asarray(raw, dtype=np.complex128)


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthesize a 2x2 or 4x4 unitary matrix into a quantum circuit.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--gate", choices=sorted(NAMED_GATES), help="Named benchmark gate to synthesize.")
    group.add_argument("--file", type=Path, help="Path to a .npy or .json matrix file.")
    args = parser.parse_args()

    # Validate before dispatching to 1-qubit ZYZ or 2-qubit Cartan KAK synthesis.
    target = NAMED_GATES[args.gate] if args.gate else _load_matrix(args.file)
    u = validation.validate_unitary(target)
    circuit = zyz.synthesize_single_qubit(u) if u.shape == (2, 2) else kak.synthesize_two_qubit(u)
    reconstructed = circuit.to_unitary()
    err = metrics.phase_aligned_frobenius_error(u, reconstructed)

    print(f"Qubits: {circuit.num_qubits} | Ops: {len(circuit.ops)} | CNOTs: {circuit.cnot_count()}")
    for idx, op in enumerate(circuit.ops):
        print(f"  {idx:02d}: {op.name} qubits={op.qubits} params={tuple(round(p, 6) for p in op.params)}")
    print(f"Phase-aligned Frobenius error: {err:.3e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
