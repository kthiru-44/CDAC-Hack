# Mathematical and Coding Conventions (Problem S5)

All modules in `src/unitary_synthesis/` follow these fixed conventions so every component composes without sign, phase, or qubit-ordering mismatches.

## 1. Single-Qubit Rotations and ZYZ Order

For Pauli matrices:

```math
X = \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix}, \qquad Y = \begin{pmatrix} 0 & -i \\ i & 0 \end{pmatrix}, \qquad Z = \begin{pmatrix} 1 & 0 \\ 0 & -1 \end{pmatrix}
```

Single-qubit rotation operators are defined as:

```math
R_x(\theta) = e^{-i\frac{\theta}{2}X}, \qquad R_y(\theta) = e^{-i\frac{\theta}{2}Y} = \begin{pmatrix} \cos\frac{\theta}{2} & -\sin\frac{\theta}{2} \\ \sin\frac{\theta}{2} & \cos\frac{\theta}{2} \end{pmatrix}, \qquad R_z(\theta) = e^{-i\frac{\theta}{2}Z} = \begin{pmatrix} e^{-i\theta/2} & 0 \\ 0 & e^{i\theta/2} \end{pmatrix}
```

ZYZ decomposition in matrix multiplication order:

```math
U = e^{i\alpha}\, R_z(\beta)\, R_y(\gamma)\, R_z(\delta)
```

In circuit (time) order acting on a state vector $|\psi\rangle$, `Circuit.ops` stores `[RZ(delta), RY(gamma), RZ(beta)]`. `Circuit.to_unitary()` left-multiplies each gate in sequence, reproducing `exp(i * alpha) * Rz(beta) @ Ry(gamma) @ Rz(delta)`.

## 2. Qubit Ordering (Big-Endian Convention)

- Computational basis ordering for two qubits is $|q_0 q_1\rangle \in \lbrace|00\rangle, |01\rangle, |10\rangle, |11\rangle\rbrace$.
- Local tensor products use `np.kron(U_q0, U_q1)`.
- Standard CNOT with control qubit `q0` and target qubit `q1`:

```math
\text{CNOT}_{0 \to 1} = |0\rangle\langle 0| \otimes I_2 + |1\rangle\langle 1| \otimes X = \begin{pmatrix} 1 & 0 & 0 & 0 \\ 0 & 1 & 0 & 0 \\ 0 & 0 & 0 & 1 \\ 0 & 0 & 1 & 0 \end{pmatrix}
```

Note for external baseline comparisons: Qiskit uses little-endian ordering ($|q_1 q_0\rangle$). Reverse qubit order (for example, `Operator(qc).reverse_qargs().data`) before comparing matrices with external little-endian tools.

## 3. Global-Phase-Invariant Reconstruction Error

Given target $U \in U(d)$ and reconstructed circuit unitary $\tilde{U} \in U(d)$ ($d \in \lbrace2, 4\rbrace$), the phase $\phi^*$ that minimizes $\Vert U - e^{i\phi}\tilde{U}\Vert_F$ is:

```math
e^{i\phi^*} = \frac{\mathrm{Tr}(\tilde{U}^\dagger U)}{|\mathrm{Tr}(\tilde{U}^\dagger U)|}, \qquad E_{\text{Frob}}(U, \tilde{U}) = \left\| U - e^{i\phi^*} \tilde{U} \right\|_F
```

Because $\tilde{U}^\dagger U \approx e^{i\phi} I_d$, the trace magnitude $|\mathrm{Tr}(\tilde{U}^\dagger U)| \approx d$ remains non-zero even when $\mathrm{Tr}(U) = 0$ (such as $X$, $Y$, $Z$, and CNOT).

Stage 1 acceptance requires $E_{\text{Frob}}(U, \tilde{U}) < 10^{-8}$.

## 4. Magic Basis Matrix and Pauli Diagonalization

```math
M = \frac{1}{\sqrt{2}} \begin{pmatrix} 1 & 0 & 0 & i \\ 0 & i & 1 & 0 \\ 0 & i & -1 & 0 \\ 1 & 0 & 0 & -i \end{pmatrix}
```

Identities enforced by `tests/test_conventions.py`:

- $M^\dagger M = I_4$
- For all $A, B \in SU(2)$: $O = M^\dagger (A \otimes B) M \in SO(4)$, meaning $\mathrm{Im}(O) = 0$, $O^T O = I_4$, and $\det(O) = +1$
- $M^\dagger (X \otimes X) M = \mathrm{diag}(+1, +1, -1, -1)$
- $M^\dagger (Y \otimes Y) M = \mathrm{diag}(-1, +1, -1, +1)$
- $M^\dagger (Z \otimes Z) M = \mathrm{diag}(+1, -1, -1, +1)$

## 5. Numerical Tolerances

| Constant | Default | Purpose |
| :--- | :---: | :--- |
| `UNITARY_ATOL` | `1e-10` | Input validation limit on $\Vert U^\dagger U - I\Vert_F$ |
| `GIMBAL_TOL` | `1e-12` | ZYZ gimbal-lock switch on $\vert v_{10}\vert$ and $\vert v_{00}\vert$ |
| `DEGEN_EIG_TOL` | `1e-9` | Eigenvalue clustering tolerance in KAK diagonalization |
| `WEYL_TOL` | `1e-9` | Weyl chamber boundary threshold for 0, 1, 2, or 3 CNOTs |
| `RECON_PASS_TOL` | `1e-8` | Stage 1 required maximum phase-aligned reconstruction error |
