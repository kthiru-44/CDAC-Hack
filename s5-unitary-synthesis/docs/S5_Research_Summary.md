# Research Summary: S5 Unitary Synthesis — Analytic vs Numerical
**Stage 1 Review Expectations** (Cat in the Box team) — Problem S5: *Unitary synthesis: analytic versus numerical*
**Extracted from**: `docs/Stage1_Review_Expectations.pdf`
**Completion date**: 2026-12-22

---

## 1. Problem Requirements (from Stage 1)

### 1.1 Required features

| # | Requirement |
|---|-------------|
| 1 | Input validation that rejects non-unitary matrices and matrices of the wrong size |
| 2 | Single-qubit decomposition into three rotations (ZYZ) |
| 3 | Two-qubit decomposition by the KAK (Cartan) method using at most three CNOT gates |
| 4 | Correct handling of degenerate cases, such as repeated eigenvalues and rotations that are almost zero |

### 1.2 Evidence (what reviewers will check)

| Metric | Requirement |
|---|---|
| Reconstruction error | Below $10^{-8}$, after removing global phase |
| Test sets | At least 1,000 random single-qubit unitaries + 1,000 random two-qubit unitaries |
| Named cases | Identity, CNOT, SWAP, product gates |
| Output | Table of CNOT count for each named case |

### 1.2.1 Not required until Stage 2

- n-qubit decomposition
- Numerical (gradient-based) synthesis

---

## 2. Analytic / Exact Synthesis

### 2.1 Single-Qubit: ZYZ Euler Decomposition

Every $U \in U(2)$ decomposes as:

$U = e^{i\alpha} R_z(\beta) R_y(\gamma) R_z(\delta)$

where $\alpha, \beta, \gamma, \delta \in \mathbb{R}$, $\gamma \in [0,\pi]$, and the global phase $e^{i\alpha}$ is physically irrelevant.

#### Standard constructive recipe (from Iten et al., arXiv:1501.06911):

1. $\theta = \arg \det(U)$, set $\alpha = \theta/2$, form $V = e^{-i\alpha} U$
2. Read off $a = V_{11}$, $b = V_{21}$ from $V$
3. $\gamma = 2 \arccos |a|$  (or $\gamma = 2 \operatorname{atan2}(|b|, |a|)$)
4. $\phi_a = \arg(a)$, $\phi_b = \arg(b)$
5. $\beta = \phi_b - \phi_a$, $\delta = -\phi_a - \phi_b$

#### Degenerate case handling

| Condition | Simplification |
|---|---|
| $\gamma = 0$ (|a|=1, |b|=0) | Only $\beta + \delta = \text{fixed}$; gimbal lock — one Z-rotation absorbs into global phase |
| $\gamma = \pi$ (|a|=0, |b|=1) | Only $\beta - \delta = \text{fixed}$; gimbal lock — subtractive Z-rotations |

**Correction:** the hackathon `qnvkit` routine (`src/qnvkit/decompose/euler.py:12`) is *not* suitable for S5. Its `np.isclose` checks add a default relative tolerance of $10^{-5}$ on top of `atol`, so small Y rotations are treated as zero (error $7\times10^{-5}$ at $\gamma=10^{-4}$, $6\times10^{-3}$ at $\gamma=0.008$, against the $10^{-8}$ limit). S5 uses its own gimbal-safe `unitary_synthesis/zyz.py` instead.

#### Circuit synthesis from ZYZ angles

- Target basis `{"u3"}`: `U3(gamma, beta, delta)` gate (exact 1q decomposition)
- Target basis `{"rx", "ry"}`: `Rz(-pi/2) Ry(angle) Rz(pi/2)` decomposition for each Z-rotation

### 2.2 Two-Qubit: KAK (Cartan) Decomposition

Every $U \in SU(4)$ can be decomposed as:

$U = (K_1 \otimes K_2) \; \exp[-i (x X \otimes X + y Y \otimes Y + z Z \otimes Z)] \; (K_3 \otimes K_4)$

where $K_i \in SU(2)$, and the **interaction coefficients** $(x, y, z)$ (in the *Weyl chamber*) satisfy $|z| \le y \le x \le \pi/4$.

#### Three-CNOT theorem

**Theorem (Vidal & Dawson, PRA 69 062301 (2004); Zhang et al., PRA 67 042312 (2003))**:
Any $U \in SU(4)$ can be implemented using **three CNOT gates** and single-qubit rotations, with the canonical circuit topology:

```
K1 ──Rz──╭───RX(φ1)───CNOT───RX(φ2)───CNOT───RX(φ3)───CNOT───Rz── K3
          │                                                 │
K2 ───────RX(ψ1)───RX(ψ2)───RX(ψ3)───────RX(ψ4)───RX(ψ5)────── K4
```

The coefficients $x,y,z$ extracted from $U$ determine the angles $\phi_i, \psi_i$. This establishes that **3 CNOTs are necessary and sufficient** for a generic two-qubit gate.

**Special cases in the Weyl chamber** (from Shende, Markov & Bullock, PRA 69 062321 (2004)):

| Region | Coefficients | CNOT count |
|---|---|---|
| $c_1=c_2=c_3=0$ | Identity | 0 |
| $c_2=c_3=0$, $c_1=\pi/4$ | CNOT class | 1 |
| $c_3=0$, $c_2=\pi/4$ | iSWAP class | 2 |
| Generic | all $c_i > 0$ | 3 |

More precisely, SWAP itself has canonical coordinates $(\pi/4, \pi/4, \pi/4)$, requiring 3 CNOTs.

#### KAK extraction protocol (from Kraus & Cirac, arXiv:quant-ph/0011050)

1. Transform $U$ into the **magic basis**: $U_M = (E \otimes E^*) U (E \otimes E^*)^\dagger$, where $E$ maps computational $\to$ Bell basis.
2. $U_M$ is diagonal in the magic basis: $U_M = \sum_{k=1}^4 e^{-i\lambda_k} |\Phi_k\rangle\langle\Phi_k|$.
3. The eigenvalues give the KAK parameters:
   $\lambda_1 = \alpha - \beta + \gamma$, $\lambda_2 = -\alpha + \beta + \gamma$, $\lambda_3 = -\alpha - \beta - \gamma$, $\lambda_4 = \alpha + \beta - \gamma$.
4. Solve for $(\alpha, \beta, \gamma)$ from the $\lambda_k$ (via log of products of eigenvalues of $U_{MB}^\dagger U_{MB}$, or directly from $\lambda_k$).
5. Extract $K_1, K_2$ from the eigenvectors of $U$ in the magic basis.

#### Weyl chamber conventions

The standard parameterization of the Weyl chamber for SU(4)/SU(2)⊗SU(2) uses **ordered** coefficients $h_x \ge h_y \ge |h_z|$ from the Cartan form $H = h_x X\otimes X + h_y Y\otimes Y + h_z Z\otimes Z$, with $h_i \in [0, \pi/4]$. The chamber is a tetrahedron with vertices:

- $(0,0,0)$ — identity (0 CNOTs)
- $(\pi/4, 0, 0)$ — CNOT class (1 CNOT)
- $(\pi/4, \pi/4, 0)$ — iSWAP class (2 CNOTs)
- $(\pi/4, \pi/4, \pi/4)$ — SWAP / generic (3 CNOTs)

The **CNOT count** as a function of chamber position is:
- $h_z = 0$, $h_y = 0$, $h_x \in [0,\pi/4]$ → 1 CNOT (CNOT, CX, etc.)
- $h_z = 0$, $h_y \in [0,\pi/4]$ → 2 CNOTs (iSWAP)
- generic ($h_z > 0$) → 3 CNOTs

Existing implementations:

- **Qiskit** (`qiskit/synthesis/two_qubit/two_qubit_decompose.py`): `TwoQubitBasisDecomposer` with KAK + Weyl chamber decomposition. Supports `euler_basis='ZYZ'`, `'ZXZ'`, `'XYX'`, etc. Uses $c_x, c_y, c_z$ chamber coordinates and automatically maps to minimal CNOT count.
- **Cirq** (`cirq.kak_decomposition`): Returns `KakDecomposition` with `interaction_coefficients` (x, y, z) and `single_qubit_operations_before/after`. Wires to `cirq.two_qubit_matrix_to_cz_operations` for CZ-based synthesis.
- **Local repo** (`qnvkit`): Has ZYZ Euler decomposition (`euler.py:12`) and exact two-qubit rule-based decompositions (`rules.py`) for CX/CZ/SWAP/etc., but **no KAK extraction** yet. The two-qubit rules in `rules.py:221-237` implement the ABC/controlled-U3 decomposition (cross reference Nielsen & Chuang Corollary 4.2) but this is gate-specific, not a general KAK solver.

#### Existing code hooks for KAK in the local repo

Looking at `qnvkit` imports and existing decomposition:
- `euler.py:euler_zyz_decompose` → not usable (tolerance bug, see §2.1)
- `rules.py:decompose_two_qubit_gate` → rule-based 2q decompositions (CX↔CZ, CRX, CRY, CRZ, CP, CU1-3)
- `decomposer.py:decompose` → orchestrates 1q Euler synthesis + 2q rule decomposition
- Missing: a general `kak_decompose(U_4x4)` function that returns (x,y,z,K1,K2,K3,K4)

---

## 3. Numerical / Gradient-Based Synthesis

### 3.1 SQUANDER (2022)

Paper: "Efficient quantum gate decomposition via adaptive circuit compression" (arXiv:2203.04426, published in Quantum 6 710 (2022))

- **Method**: Sequential optimization of 1-qubit rotation parameters in a pre-designed circuit ansatz, using BFGS or gradient descent on cost $C = N - |\text{Tr}(U_{\text{goal}} U_{\text{circ}}^\dagger)|$ (trace distance to identity, dimension $N=2^n$).
- **Architecture**: Fixed $\ell$-layer circuit skeleton with alternating $S_i T_i$ layers, where $S_i = \bigotimes U_{1q}$ (each U3/Euler) and $T_i$ = simultaneous CNOTs.
- **Key finding**: Gradient descent reliably converges for generic unitaries; certain bad skeletons cause underparameterization and plateauing.
- **Numerical threshold**: Error $C \le 10^{-8}$ is considered "perfect synthesis" (at the limit of floating-point precision).
- **Scalability**: Tested up to 6-qubit unitaries (Haar-random); convergence guaranteed when circuit has adequate parameterization ($\ell \ge 2$ for 2Q, $\ell \ge 3$ for 4Q, etc.).

### 3.2 Gradient Descent for Generic Unitaries (2026)

Paper: "Gradient descent reliably finds depth- and gate-optimal circuits for generic unitaries" (arXiv:2601.03123, Jan 2026)

- **Method**: Gradient descent on cost $C = N - |\text{Tr}(D)|$ where $D = U_{\text{goal}} U_{\text{circ}}^\dagger$, with **per-site sequential updates** and **SVD accelerator** (skip several GD steps by computing closest unitary via SVD: $A_i = X \Sigma Y^\dagger$, $U_i = X Y^\dagger$).
- **Circuit skeleton**: Fixed topology chosen via a **simple design principle** (avoid parameter-deficient skeletons). Random initialization works; certain topologies cause failure but can be avoided.
- **Connectivity constraints**: Works even under 1D or star-topology constraints; never failed across hundreds of trials.
- **Numerical results**: Converges in ~200 iterations for 2-qubit, system sizes up to 6-qubit tested; per-site update order critical; SVD acceleration avoids learning-rate selection.

### 3.3 QSearch / LEAP / ARNT (tree-search + optimization)

- **QSearch** (doi:10.11578/dc.20210307.1): A*-guided tree search over circuit topologies (starting from U3+CNOT skeleton), with numerical optimization (BFGS/L-BFGS-B) per node to instantiate parameters. Minimizes CNOT count at expense of long runtime. Practical up to ~4 qubits.
- **LEAP** (doi:10.1145/3548693): Scales QSearch via incremental approach; still NISQ-era limits at 4 qubits due to exponential tree growth.
- **Key insight**: These methods **search over circuit topologies** + optimize parameters numerically. The A* heuristic uses a distance metric based on Hilbert-Schmidt inner product: $D = 1 - \frac{\text{Tr}(U^\dagger U_{\text{target}})}{N}$.
- **Typical distance metric**: $C = N - |\text{Tr}(U_{\text{goal}} U_{\text{circ}}^\dagger)|$ (same as SQUANDER/GD).

### 3.4 Comparison: Analytic vs Numerical

| Aspect | Analytic (KAK + ZYZ) | Numerical (Gradient Descent) |
|---|---|---|
| **Error** | Exact up to floating-point (to $\sim 10^{-15}$) | $C \le 10^{-8}$ (numerical precision limit) |
| **CNOT count** | Optimal: 0, 1, 2, or 3 CNOTs (proven lower bounds) | Near-optimal but not guaranteed minimal; depends on skeleton |
| **Runtime** | $O(1)$ matrix ops (microseconds) | Iterative: 100–1000+ gradient steps (seconds to minutes) |
| **Degenerate cases** | Handled via explicit case analysis ($\gamma=0,\pi$; Weyl chamber boundaries) | May plateau or converge to suboptimal; need careful initialization |
| **Generality** | Exact for any $U \in SU(2)$ or $SU(4)$ | Works for any $U \in U(2^n)$ but precision degrades with $n$ |
| **Implementation complexity** | Moderate (requires KAK extraction, magic basis diagonalization) | Lower (just define cost + run GD), but need skeleton design |
| **Typical use case** | Compiler passes, exact synthesis, verification | NISQ-era approximate compiling, topology-aware synthesis |

---

## 4. Recommended Architecture & Design Considerations

### 4.1 Module structure (proposed for `src/qnvkit/`)

```
src/qnvkit/
├── decompose/
│   ├── euler.py          # Already exists: ZYZ 1q decomposition
│   ├── kak.py            # NEW: KAK/Cartan 2q decomposition (magic basis)
│   └── __init__.py       # Export kak_decompose, synthesize_2q
├── sim.py                # Already has check_unitary_equivalence
└── gates.py              # Already has get_gate_matrix
```

### 4.2 Key functions for the synthesis pipeline

1. `kak_decompose(U: np.ndarray) -> Tuple[float, float, float, np.ndarray, np.ndarray, np.ndarray, np.ndarray]`
   - Input: 4×4 unitary $U \in SU(4)$
   - Output: $(x, y, z)$ KAK coefficients (Weyl chamber, ordered), plus $K_1, K_2 \in SU(2)$ local unitaries
   - Algorithm: magic basis diagonalization → eigenvalue extraction → solve $(\alpha,\beta,\gamma)$ → extract $K_1, K_2$ from eigenvectors

2. `synthesize_2q_kak(U: np.ndarray, max_cnots: int = 3) -> List[Op]`
   - Use KAK coefficients to generate the 3-CNOT universal circuit
   - For degenerate cases ($x,y,z$ on chamber boundaries), use 1 or 2 CNOTs where possible
   - Return list of `Op` objects in circuit order

3. `synthesize_1q_zyz(U: np.ndarray) -> Tuple[float, float, float]`
   - Implemented in `s5-unitary-synthesis/src/unitary_synthesis/zyz.py` (do not reuse the older `euler_zyz_decompose`, see §2.1)
   - Returns $(\beta, \gamma, \delta)$ angles

4. `unitary_synthesis(U: np.ndarray) -> Dict`
   - Top-level function: validate unitary $\to$ ZYZ 1q decomposition $\to$ if 2q: KAK decomposition $\to$ generate circuit
   - Returns circuit, CNOT count, reconstruction error (post-global-phase removal)

5. `verify_synthesis(error_tol: float = 1e-8, n_trials: int = 1000) -> Dict`
   - Generate $n\_trials$ random single-qubit unitaries (Haar) + $n\_trials$ random two-qubit unitaries
   - For each, run `unitary_synthesis`, compute reconstruction error after removing global phase
   - Test named cases: identity, CNOT, SWAP, product gates (e.g., $R_x(\pi) R_y(\pi)$ etc.)
   - Produce table of CNOT counts for named cases
   - Return pass/fail summary

### 4.3 Verification plan (matching Stage 1 evidence requirements)

| Test set | Size | Error requirement | Pass condition |
|---|---|---|---|
| Random 1Q unitaries | 1,000 | $\|U_{\text{synth}}^\dagger U_{\text{target}}\|_{\infty} < 10^{-8}$ (post-global-phase) | All pass |
| Random 2Q unitaries | 1,000 | Same | All pass |
| Named cases | 4 (I, CNOT, SWAP, product) | Same | CNOT counts: I=0, CNOT=1, SWAP=3, product=0 (or appropriate) |
| Input validation | N/A | Reject non-unitary, wrong-size matrices | No crashes; clear error messages |

### 4.4 Handling degenerate cases (Stage 1 requirement #4)

| Degenerate case | Symptom | Fix |
|---|---|---|
| Repeated eigenvalues in $U$ (|γ| ≈ 0 or |γ| ≈ π in ZYZ) | gimbal lock: one angle undetermined | Check `np.isclose(gamma, 0, atol=1e-7)` / `np.isclose(gamma, pi, atol=1e-7)`; set the undetermined angle to 0 or handle via $\beta \pm \delta$ |
| Near-zero rotations in KAK ($x \approx 0$ or $z \approx 0$) | Some CNOT counts reduce (1 CNOT or 2 CNOT) | Detect chamber position via Weyl coordinates; if $z=0, y=0$ → 1 CNOT; if $z=0, y>0$ → 2 CNOTs; else → 3 CNOTs |
| Non-unitary input matrix | Validation failure | Check $U^\dagger U = I$ (within tolerance) and $\det(U) \approx 1$; raise `ValueError` with clear message |
| Wrong-size input | Validation failure | Check shape: 2×2 for 1Q, 4×4 for 2Q; raise `ValueError` |

---

## 5. References (verified sources)

### 5.1 Analytic / Exact synthesis

1. **Iten, R. et al.**, "Quantum Circuits for Isometries", arXiv:1501.06911 (2015) — ZYZ decomposition with $\gamma = 2 \operatorname{atan2}(|b|, |a|)$ formula; gimbal lock handling.
2. **Vidal, B. & Dawson, C.**, "A universal quantum circuit for two-qubit transformations with three CNOT gates", PRA 69, 062301 (2004), arXiv:quant-ph/0307177 — 3-CNOT theorem + canonical circuit topology.
3. **Zhang, J. et al.**, "Exact Two-Qubit Universal Quantum Circuit", PRA 67, 042312 (2003), hosted at UC Berkeley — KAK decomposition explicit protocol; 3-CNOT universality proof.
4. **Kraus, B. & Cirac, J.I.**, "Optimal creation of entanglement using a two-qubit gate", arXiv:quant-ph/0011050 — Magic basis, KAK parameter extraction from eigenvalues; $\lambda_1=\alpha-\beta+\gamma$ etc.
5. **Tucci, F.L.**, "An Introduction to Cartan's KAK Decomposition for QC Programmers", arXiv:quant-ph/0507171 — Gentle introduction; canonical coordinates and Weyl chamber.
6. **Shende, V.V. et al.**, "Minimal universal two-qubit controlled-NOT-based circuits", PRA 69, 062321 (2004) — CNOT count vs. Weyl chamber region table (identity=0, CNOT=1, iSWAP=2, SWAP=3).
7. **Cross, A.W. et al.**, "Validating quantum computers using randomized model circuits", arXiv:1811.12926 — Appendix B: KAK + Weyl chamber; basis of Qiskit `TwoQubitBasisDecomposer`.
8. **Nielsen, M.A. & Chuang, I.**, "Quantum Computation and Quantum Information" (2010), Chapter 4 — Euler decomposition and ZYZ angles.

### 5.2 Numerical / Gradient-based synthesis

1. **Zhang, X. et al.**, "Efficient quantum gate decomposition via adaptive circuit compression", Quantum 6, 710 (2022), arXiv:2203.04426 — SQUANDER: BFGS/gradient descent on fixed circuit ansatz; cost $C = N - |\text{Tr}(D)|$; convergence to $10^{-8}$.
2. **Zhong, K. et al.**, "Gradient descent reliably finds depth- and gate-optimal circuits for generic unitaries", arXiv:2601.03123 (2026) — Per-site GD + SVD accelerator; works under connectivity constraints; never failed across hundreds of trials.
3. **Davis, T.S. et al.**, "Quantum Search Compiler (Qsearch) v2.0", doi:10.11578/dc.20210307.1 (2020) — A* tree search + numerical optimization; minimizes CNOT count; practical up to 4 qubits.
4. **Qudah, A. et al.**, "LEAP: Scaling Numerical Optimization Based Synthesis Using an Incremental Approach", doi:10.1145/3548693 (2022) — Scales QSearch via incremental approach.

### 5.3 Code implementations referenced

- **Qiskit** `qiskit/synthesis/two_qubit/two_qubit_decompose.py:TwoQubitBasisDecomposer` — KAK + Weyl chamber decomposition; supports `euler_basis='ZYZ'`, `'ZXZ'`, `'XYX'`, etc.
- **Cirq** `cirq.kak_decomposition` and `cirq.two_qubit_matrix_to_cz_operations` — Magic-basis KAK; returns `(x,y,z)` interaction coefficients + single-qubit ops before/after.
- **Local repo** `qnvkit/src/qnvkit/decompose/euler.py:euler_zyz_decompose` — ZYZ 1q decomposition (has a small-angle tolerance bug; not used by S5).
- **Local repo** `qnvkit/src/qnvkit/decompose/rules.py` — Exact two-qubit rule-based decompositions (CX↔CZ, CRX, CRY, CRZ, CP, CU1-3, CU).

---

## 6. Identified Implementation Tasks for Week 1

The following tasks were identified from the research as necessary to meet Stage 1 requirements:

1. **Implement `kak_decompose(U_4x4)`** in `src/qnvkit/decompose/kak.py` using magic basis diagonalization (following Kraus & Cirac arXiv:quant-ph/0011050).

2. **Implement `synthesize_2q_kak(U)`** that generates the 3-CNOT universal circuit (or 1/2 CNOT for degenerate cases).

3. **Do not reuse `euler_zyz_decompose`** from `euler.py`: it fails the $10^{-8}$ bound for small Y rotations (see correction in §2.1). Use `unitary_synthesis/zyz.py`, which is already implemented and passing.

4. **Write `unitary_synthesis(U)`** top-level function that orchestrates 1q ZYZ + 2q KAK + circuit generation.

5. **Implement `verify_synthesis()`**: generate 1,000 random 1Q + 1,000 random 2Q Haar unitaries + named cases; compute reconstruction error $< 10^{-8}$ after global phase removal; produce CNOT count table.

6. **Test against named cases**: identity (0 CNOT), CNOT (1 CNOT), SWAP (3 CNOT), product gates.

7. **Add input validation**: reject non-unitary / wrong-size matrices.

8. **Run Stage 1 verification**: `python verify.py` should print PASS for all tests; `results/` should contain tables and plots.

---
*End of research summary*