"""Lightweight circuit representation and exact dense unitary simulator (1-2 qubits)."""

from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np

from unitary_synthesis import gates

# Lookup tables for fixed and single-parameter 1-qubit gates.
_FIXED_1Q = {
    "I": gates.I2,
    "X": gates.X,
    "Y": gates.Y,
    "Z": gates.Z,
    "H": gates.H,
    "S": gates.S,
    "T": gates.T,
}
_ROT_1Q = {"RX": gates.rx, "RY": gates.ry, "RZ": gates.rz}


@dataclass(frozen=True)
class GateOp:
    """Single quantum gate operation in big-endian qubit indexing."""

    name: str
    qubits: tuple[int, ...]
    params: tuple[float, ...] = ()


def _op_unitary(op: GateOp, num_qubits: int) -> np.ndarray:
    """Expand one GateOp into a full 2^n x 2^n matrix in big-endian order."""
    name = op.name.upper()
    if any(q < 0 or q >= num_qubits for q in op.qubits):
        raise ValueError(f"Gate {op} references qubit outside [0, {num_qubits - 1}].")

    if len(op.qubits) == 1:
        if name in _FIXED_1Q:
            g = _FIXED_1Q[name]
        elif name in _ROT_1Q:
            if len(op.params) != 1:
                raise ValueError(f"Rotation gate {name} requires 1 parameter, got {op.params}.")
            g = _ROT_1Q[name](op.params[0])
        else:
            raise ValueError(f"Unsupported 1-qubit gate '{op.name}'.")
        if num_qubits == 1:
            return g
        # Lift 1-qubit gate to 2 qubits using big-endian Kronecker order (q0 left, q1 right).
        return np.kron(g, gates.I2) if op.qubits[0] == 0 else np.kron(gates.I2, g)

    if len(op.qubits) == 2 and num_qubits == 2 and op.qubits[0] != op.qubits[1]:
        if name in ("CNOT", "CX"):
            return gates.CNOT if op.qubits == (0, 1) else gates.CNOT_10
        if name == "CZ":
            return gates.CZ
        if name == "SWAP":
            return gates.SWAP
        if name == "ISWAP":
            return gates.ISWAP
        raise ValueError(f"Unsupported 2-qubit gate '{op.name}'.")

    raise ValueError(f"Invalid gate operation {op} for {num_qubits}-qubit circuit.")


@dataclass
class Circuit:
    """Ordered sequence of gate operations (time order: ops[0] acts first) plus global phase."""

    num_qubits: int
    global_phase: float = 0.0
    ops: list[GateOp] = field(default_factory=list)

    def cnot_count(self) -> int:
        """Return total number of CNOT gates in the circuit."""
        return sum(1 for op in self.ops if op.name.upper() in {"CNOT", "CX"})

    def to_unitary(self) -> np.ndarray:
        """Reconstruct the exact 2^n x 2^n unitary matrix of the circuit."""
        if self.num_qubits not in (1, 2):
            raise ValueError(f"Stage 1 simulator supports 1 or 2 qubits, got {self.num_qubits}.")
        dim = 1 << self.num_qubits
        # Start with exp(i * global_phase) * I and left-multiply ops in time order.
        u = np.exp(1j * float(self.global_phase)) * np.eye(dim, dtype=np.complex128)
        for op in self.ops:
            u = _op_unitary(op, self.num_qubits) @ u
        return u
