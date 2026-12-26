# Problem S5 Study Textbook: Unitary Synthesis from First Principles

Team: Cat in the Box
Program: PES University (QuaNaD Lab) and C-DAC Quantum Hackathon 2026 Follow-on Project (QC-C2-02)
Update cadence: expanded every two weeks alongside each Stage 1 engineering sprint.
Further reading cross-references: standard section and theorem numbers refer to M. A. Nielsen and I. L. Chuang, *Quantum Computation and Quantum Information* (10th Anniversary Edition, 2010), abbreviated as **N&C** (in the team PDF copy, `PDF page = book page + 34`).

## Edition Roadmap

| Edition | Sprint | Dates | Status | Scope |
| :--- | :--- | :--- | :--- | :--- |
| Edition 1 | Sprint 1 | 14 Dec 2026 to 28 Dec 2026 | Complete | Physical motivation, parameter-counting bounds, complex linear algebra, Hilbert spaces, Bloch sphere geometry, Pauli and rotation Lie algebra, multi-qubit tensor products, endianness, phase and error propagation bounds, SU(2) ZYZ derivation, floating-point stability, gimbal lock, Haar measure theory, and line-by-line Sprint 1 code walkthrough |
| Edition 2 | Sprint 2 | 29 Dec 2026 to 11 Jan 2027 | Planned | U(4) to SU(4) projection, Magic Basis isomorphism SU(2) x SU(2) to SO(4), rank-1 SVD Kronecker factorization, Cartan KAK decomposition, and 3-CNOT canonical synthesis |
| Edition 3 | Sprint 3 | 12 Jan 2027 to 25 Jan 2027 | Planned | Repeated-eigenvalue KAK via simultaneous real-symmetric diagonalization, Weyl chamber geometry, optimal 0/1/2/3-CNOT reduction, and benchmark artifact generation |
| Edition 4 | Sprint 4 | 26 Jan 2027 to 08 Feb 2027 | Planned | Bridge to Stage 2 (n-qubit Quantum Shannon Decomposition and gradient-based synthesis) and full Stage 1 oral defense preparation |

---

# Edition 1 (Sprint 1): Theoretical Foundations, Single-Qubit Synthesis, and Sprint 1 Code

---

## Chapter 1: Physics, Compiler Motivation, and Parameter-Counting Bounds

### 1.1 Why Quantum Hardware Cannot Run an Arbitrary Matrix Directly

In quantum mechanics, the state of an isolated $n$-qubit processor changes continuously over time according to the Schrodinger equation:

```math
i\hbar \frac{d}{dt}|\psi(t)\rangle = H(t)|\psi(t)\rangle
```

Here $H(t)$ is a $2^n \times 2^n$ Hermitian matrix called the **Hamiltonian**, representing the physical control fields (microwave pulses on superconducting transmons, laser pulses on trapped ions, or voltage pulses on spin qubits). If a constant Hamiltonian $H$ is applied for duration $t$, integrating the differential equation gives:

```math
|\psi(t)\rangle = \exp\!\left(-\frac{i}{\hbar} H t\right) |\psi(0)\rangle = U|\psi(0)\rangle
```

Because $H$ is Hermitian ($H^\dagger = H$), the resulting time-evolution matrix $U$ is always **unitary** ($U^\dagger U = I$).

In principle, if an experimentalist could engineer *any* $2^n \times 2^n$ Hermitian Hamiltonian $H$ simultaneously across all $n$ qubits, they could run any unitary matrix $U$ in a single pulse. Physically, nature only provides **local** 1-body and 2-body interactions:

1. Driving a single qubit with an oscillating microwave field generates single-qubit rotations $R_x(\theta)$ and $R_y(\theta)$, while shifting the microwave reference-frame clock phase implements $R_z(\theta)$ in software with zero pulse duration ("virtual Z" gates).
2. Coupling two neighboring qubits generates a fixed two-qubit entangling interaction (such as cross-resonance $\sim Z \otimes X$, $Z \otimes Z$, or $X \otimes X + Y \otimes Y$), which hardware calibration packages into a single standard entangling gate such as **CNOT**, **CZ**, or **iSWAP**.

Meanwhile, quantum algorithms, block-encodings, custom oracles, and compiler optimization passes routinely specify operations as dense $2^n \times 2^n$ unitary matrices. **Unitary synthesis** is the mathematical and algorithmic compiler pass that translates any valid unitary matrix $U \in U(2^n)$ into an exact circuit composed solely of single-qubit rotations and CNOT gates.

### 1.2 Why Gate Count Optimization Matters (Especially CNOT Count)

On current quantum processors (and in C-DAC's Qniverse simulation and hardware compilation workflows), single-qubit gates and two-qubit gates have dramatically different physical costs:

- A typical single-qubit rotation takes 20 to 40 nanoseconds with error rates around $10^{-4}$ (and $R_z$ frame updates are essentially noiseless).
- A two-qubit CNOT gate takes 100 to 500 nanoseconds with error rates around $5 \times 10^{-3}$ to $10^{-2}$ (roughly 10 to 100 times noisier and 5 to 10 times slower than a single-qubit gate).

Therefore, the primary cost metric of a synthesized circuit is **two-qubit gate count (CNOT count)**. A naive textbook decomposition (see N&C Section 4.5.1 and 4.5.2, pp. 188 to 194) proves that single-qubit gates plus CNOT are **universal** by factoring a $d \times d$ unitary into up to $d(d-1)/2$ two-level unitaries via Gaussian-elimination-like Givens rotations and Gray codes. While that proves universality, it scales as $O(n^2 4^n)$ gates and wastes CNOTs even on two qubits.

Problem S5 solves unitary synthesis properly across two stages:

- **Stage 1 (our current milestone, due Feb 2027):** Build an exact, numerically stable analytic synthesis engine from first principles for 1-qubit unitaries (ZYZ decomposition, at most 3 rotations) and 2-qubit unitaries (Cartan KAK decomposition, at most 3 CNOTs, reducing automatically to 0, 1, or 2 CNOTs whenever possible), handling all degenerate cases and achieving reconstruction error below $10^{-8}$ after global phase removal.
- **Stage 2 (due Jul 2027):** Extend analytic synthesis to $n$ qubits (via Quantum Shannon Decomposition, which uses our Stage 1 two-qubit KAK engine as its base case) and benchmark it head-to-head against gradient-based numerical optimization on gate count, accuracy, and runtime.

### 1.3 Parameter Counting: Why 3 Rotations for 1 Qubit and 3 CNOTs for 2 Qubits Are Necessary

Before diving into matrix decompositions, you can prove the exact minimum gate counts using pure **dimension counting** (degrees of freedom). Reviewers love this argument because it explains *why* the formulas take the shape they do.

#### Step 1: How many independent real numbers live inside a $d \times d$ unitary matrix?

- A general $d \times d$ complex matrix $A$ has $d^2$ complex entries. Since each complex number $a + ib$ has 2 real numbers, $A$ starts with **$2d^2$ real parameters**.
- The unitarity condition $U^\dagger U = I_d$ imposes matrix equations between columns $u_1, \dots, u_d$ of $U$:
  1. **Diagonal equations ($i = j$):** $u_i^\dagger u_i = \sum_{k=1}^d |U_{ki}|^2 = 1$. Each sum of squared magnitudes is automatically real, giving **$d$ real constraints**.
  2. **Upper-triangular off-diagonal equations ($1 \le i < j \le d$):** $u_i^\dagger u_j = 0$. There are $\frac{d(d-1)}{2}$ such complex equations. Setting a complex number to zero sets both its real and imaginary parts to zero, giving **$2 \cdot \frac{d(d-1)}{2} = d(d-1)$ real constraints**.
  *(The lower-triangular equations $u_j^\dagger u_i = (u_i^\dagger u_j)^* = 0$ are just conjugates of the upper-triangular ones, so they add no new constraints.)*
- Total independent real constraints: $d + d(d - 1) = d^2$.
- Remaining free real parameters in $U(d)$:

```math
\dim_{\mathbb{R}} U(d) = 2d^2 - d^2 = d^2
```

- Because $U$ and $e^{i\alpha} U$ represent the exact same physical quantum operation, removing the 1 unobservable global phase $\alpha$ projects $U(d)$ onto $SU(d)$ ($\det U = +1$), leaving:

```math
\dim_{\mathbb{R}} SU(d) = d^2 - 1
```

#### Step 2: Apply this to 1 qubit ($d = 2$)

- $\dim_{\mathbb{R}} U(2) = 2^2 = 4$ parameters ($\alpha, \beta, \gamma, \delta$).
- $\dim_{\mathbb{R}} SU(2) = 2^2 - 1 = 3$ physical parameters ($\beta, \gamma, \delta$).
- Each single-qubit rotation gate $R_z(\theta)$ or $R_y(\theta)$ supplies **1 real parameter**. Therefore, **no 2-rotation template** like $R_z(\beta)R_y(\gamma)$ can ever cover the 3-dimensional space $SU(2)$; **3 rotations** ($R_z(\beta)R_y(\gamma)R_z(\delta)$) are the minimum possible universal 1-qubit template.

#### Step 3: Apply this to 2 qubits ($d = 4$)

- $\dim_{\mathbb{R}} U(4) = 4^2 = 16$ parameters.
- $\dim_{\mathbb{R}} SU(4) = 4^2 - 1 = 15$ physical parameters.

Now count the maximum number of independent physical parameters achievable by a 2-qubit circuit with $k$ CNOT gates:

1. **$k = 0$ CNOTs:** The circuit is a pure tensor product $A_0 \otimes B_0$ with $A_0, B_0 \in SU(2)$. That has $3 + 3 = \mathbf{6}$ parameters (far short of 15).
2. **Adding 1 CNOT ($k = 1$):** Place two general 1-qubit gates $A_1, B_1 \in SU(2)$ after $\text{CNOT}_{0\to 1}$. Naively that adds $3 + 3 = 6$ parameters, **except** two Continuous 1-qubit rotations **commute straight through CNOT** and get absorbed into the initial layer $A_0 \otimes B_0$:
   - Any $R_z(\theta)$ on the control wire (`q0`) is diagonal, so $(R_z(\theta) \otimes I)\,\text{CNOT}_{0\to 1} = \text{CNOT}_{0\to 1}\,(R_z(\theta) \otimes I)$ (1 redundant parameter).
   - Any $R_x(\phi)$ on the target wire (`q1`) commutes with the target $X$ flip, so $(I \otimes R_x(\phi))\,\text{CNOT}_{0\to 1} = \text{CNOT}_{0\to 1}\,(I \otimes R_x(\phi))$ (1 redundant parameter).
   So each CNOT + post-layer of 1Q gates adds at most $6 - 2 = \mathbf{4}$ new physical degrees of freedom!
   With **1 CNOT**, maximum physical parameters $= 6 + 4 = \mathbf{10} < 15$.
3. **Adding a 2nd CNOT ($k = 2$):** Adds at most 4 more parameters: $10 + 4 = \mathbf{14} < 15$! Even a 2-CNOT circuit can cover at most a **14-dimensional hypersurface** inside 15-dimensional $SU(4)$ (a set of measure zero!).
4. **Adding a 3rd CNOT ($k = 3$):** Reaches $14 + 4 = 18 \ge \mathbf{15}$ parameters, finally covering all 15 dimensions of $SU(4)$!

This simple counting proof shows:
- Generic Haar-random $U(4)$ matrices **require 3 CNOTs** with 100% probability.
- Special lower-dimensional subfamilies sit on lower strata: product gates (6D) need **0 CNOTs**, CNOT-equivalent gates need **1 CNOT**, and a 14D boundary family (including iSWAP and real orthogonal gates in $SO(4)$) needs **2 CNOTs**.

#### Step 4: Apply this to $n$ qubits ($d = 2^n$)

$\dim_{\mathbb{R}} SU(2^n) = 4^n - 1$. Because each elementary gate contributes only $O(1)$ continuous parameters, synthesizing an arbitrary $n$-qubit unitary requires $\Omega(4^n)$ gates in the worst case (see N&C Section 4.5.4, pp. 198 to 200). That exponential growth is why saving constant factors at the 1-qubit and 2-qubit base cases makes or breaks multi-qubit synthesis in Stage 2.

---

## Chapter 2: Complex Linear Algebra and Quantum Mechanics In Depth

For deeper reading alongside this chapter, see N&C Section 1.2 (pp. 13 to 17) and Sections 2.1 to 2.2 (pp. 61 to 96).

### 2.1 Complex Numbers, Polar Geometry, and `atan2`

Every complex number $z = x + iy$ ($x, y \in \mathbb{R}, i^2 = -1$) has two representations:

- **Cartesian:** real part $x = \mathrm{Re}(z)$ and imaginary part $y = \mathrm{Im}(z)$, with conjugate $z^* = x - iy$.
- **Polar:** magnitude $r = |z| = \sqrt{z^* z} = \sqrt{x^2 + y^2} \ge 0$ and phase angle $\phi = \arg(z) \in (-\pi, \pi]$, related by Euler's identity:

```math
z = r e^{i\phi} = r(\cos\phi + i\sin\phi)
```

Why we always extract phase using $\mathrm{atan2}(y, x)$ (`np.angle(z)` in NumPy) rather than $\arctan(y/x)$:
- $\arctan(y/x)$ divides by zero when $x = 0$ and cannot distinguish $(x, y) = (1, 1)$ ($\phi = +\pi/4$) from $(-1, -1)$ ($\phi = -3\pi/4$) because both have ratio $y/x = +1$.
- $\mathrm{atan2}(y, x)$ inspects the signs of $x$ and $y$ separately, returning the exact unique angle in $(-\pi, \pi]$ across all four quadrants without division by zero.

Useful complex identities used constantly in unitary synthesis:
1. $|e^{i\phi}| = \sqrt{\cos^2\phi + \sin^2\phi} = 1$ for every real $\phi$.
2. $(e^{i\phi})^* = e^{-i\phi} = (e^{i\phi})^{-1}$.
3. $|z_1 z_2| = |z_1|\,|z_2|$ and $\arg(z_1 z_2) \equiv \arg(z_1) + \arg(z_2) \pmod{2\pi}$.
4. $z + z^* = 2\mathrm{Re}(z)$ and $z - z^* = 2i\mathrm{Im}(z)$.

### 2.2 Hilbert Spaces, Bras, Kets, Inner Products, and Outer Products

In finite-dimensional quantum computing (N&C Section 2.1.4, p. 66), a **Hilbert space** $\mathcal{H}$ is simply $\mathbb{C}^d$: the space of $d$-component complex column vectors equipped with the standard complex inner product.

#### Kets and Bras
- A **ket** $|\psi\rangle \in \mathbb{C}^d$ is a $d \times 1$ column vector:

```math
|\psi\rangle = \begin{pmatrix} \psi_0 \\ \psi_1 \\ \vdots \\ \psi_{d-1} \end{pmatrix}
```

- Its dual **bra** $\langle\psi| = (|\psi\rangle)^\dagger$ is the $1 \times d$ conjugate-transposed row vector:

```math
\langle\psi| = \begin{pmatrix} \psi_0^* & \psi_1^* & \cdots & \psi_{d-1}^* \end{pmatrix}
```

#### The Inner Product $\langle\phi|\psi\rangle$ (Row times Column = Scalar)
Multiplying a $1 \times d$ bra on the left by a $d \times 1$ ket on the right produces a single complex number:

```math
\langle\phi|\psi\rangle = \sum_{k=0}^{d-1} \phi_k^* \psi_k
```

Three defining properties (check why the conjugate sits on the *first* vector!):

**1. Conjugate symmetry:** $\langle\phi|\psi\rangle = \langle\psi|\phi\rangle^*$.

**2. Linearity in the second slot, conjugate-linearity in the first slot:**

```math
\langle\phi | (a|\psi_1\rangle + b|\psi_2\rangle) = a\langle\phi|\psi_1\rangle + b\langle\phi|\psi_2\rangle, \qquad (\langle\phi|\cdot c)|\psi\rangle = c^*\langle\phi|\psi\rangle
```

If we did not conjugate the first slot, $\langle\psi|\psi\rangle$ for $|\psi\rangle = (i, 0)^T$ would be $i^2 = -1$ instead of $+1$.

**3. Positive definiteness:** $\langle\psi|\psi\rangle = \sum_{k=0}^{d-1} |\psi_k|^2 \ge 0$, with equality if and only if $|\psi\rangle = 0$. The Euclidean norm (length) is $\Vert |\psi\rangle\Vert = \sqrt{\langle\psi|\psi\rangle}$.

Two vectors are **orthogonal** if $\langle\phi|\psi\rangle = 0$. A basis $\lbrace|0\rangle, |1\rangle, \dots, |d-1\rangle\rbrace$ is **orthonormal** if $\langle j | k \rangle = \delta_{jk}$ (equals $1$ when $j = k$, and $0$ when $j \neq k$).

#### The Outer Product $|\psi\rangle\langle\phi|$ (Column times Row = $d \times d$ Matrix)
Reversing the order multiplies a $d \times 1$ column by a $1 \times d$ row, producing a **$d \times d$ matrix**:

```math
(|\psi\rangle\langle\phi|)_{jk} = \psi_j \phi_k^*
```

Look at how clean associative multiplication becomes in Dirac notation:

```math
\big(|\psi\rangle\langle\phi|\big)|v\rangle = |\psi\rangle \big(\langle\phi|v\rangle\big) = \langle\phi|v\rangle\,|\psi\rangle
```

The operator $|\psi\rangle\langle\phi|$ simply takes $|v\rangle$, measures its overlap $\langle\phi|v\rangle$ with $|\phi\rangle$, and outputs $|\psi\rangle$ scaled by that scalar!

#### Completeness Relation (Resolution of the Identity)
For any orthonormal basis $\lbrace|k\rangle\rbrace_{k=0}^{d-1}$:

```math
\sum_{k=0}^{d-1} |k\rangle\langle k| = I_d
```

*Proof:* Apply the left-hand side to any vector $|v\rangle = \sum_{j=0}^{d-1} v_j |j\rangle$:

```math
\left(\sum_{k=0}^{d-1} |k\rangle\langle k|\right)|v\rangle = \sum_{k=0}^{d-1} |k\rangle \langle k | \left(\sum_{j=0}^{d-1} v_j |j\rangle\right) = \sum_{k,j} v_j |k\rangle \underbrace{\langle k | j \rangle}_{\delta_{kj}} = \sum_{k=0}^{d-1} v_k |k\rangle = |v\rangle
```

Inserting $I = \sum_k |k\rangle\langle k|$ twice turns any abstract operator $A$ into its explicit matrix entries $A_{jk} = \langle j | A | k \rangle$:

```math
A = I A I = \left(\sum_j |j\rangle\langle j|\right) A \left(\sum_k |k\rangle\langle k|\right) = \sum_{j,k} \langle j | A | k \rangle\, |j\rangle\langle k|
```

### 2.3 Qubits, Born's Rule, and the Deep Geometry of the Bloch Sphere

For a single qubit ($d = 2$), the computational basis is $|0\rangle = \binom{1}{0}$ and $|1\rangle = \binom{0}{1}$. Any normalized state satisfies:

```math
|\psi\rangle = \alpha|0\rangle + \beta|1\rangle, \qquad |\alpha|^2 + |\beta|^2 = 1
```

By **Born's rule** (Postulate 3 of quantum mechanics, N&C Section 2.2.3, pp. 84 to 89):
- Measuring in the $\lbrace|0\rangle, |1\rangle\rbrace$ basis yields outcome `0` with probability $p(0) = |\langle 0|\psi\rangle|^2 = |\alpha|^2$ and collapses the state to $|0\rangle$, or yields `1` with probability $p(1) = |\langle 1|\psi\rangle|^2 = |\beta|^2$ and collapses the state to $|1\rangle$.
- More generally, measuring in *any* orthonormal basis $\lbrace|v_0\rangle, |v_1\rangle\rbrace$ yields outcome $k$ with probability $p(k) = |\langle v_k|\psi\rangle|^2$.

#### Full Derivation of Bloch Sphere Coordinates and Pauli Expectation Values
Write $\alpha = r_0 e^{i\gamma}$ and $\beta = r_1 e^{i(\gamma + \phi)}$ with $r_0, r_1 \ge 0$. Since $r_0^2 + r_1^2 = 1$, there is a unique angle $\theta/2 \in [0, \pi/2]$ (meaning $\theta \in [0, \pi]$) such that $r_0 = \cos(\theta/2)$ and $r_1 = \sin(\theta/2)$. Factoring out the unobservable global phase $e^{i\gamma}$ gives:

```math
|\psi\rangle = \cos\frac{\theta}{2}|0\rangle + e^{i\phi}\sin\frac{\theta}{2}|1\rangle
```

Why does $(\theta, \phi)$ correspond to the 3D Cartesian unit vector $\vec{r} = (\sin\theta\cos\phi, \sin\theta\sin\phi, \cos\theta)$? Compute the quantum expectation values $\langle P \rangle = \langle\psi|P|\psi\rangle$ of the three Pauli operators $X, Y, Z$:

**1. $Z$ expectation value:**

```math
\langle\psi|Z|\psi\rangle = \begin{pmatrix} \cos\frac{\theta}{2} & e^{-i\phi}\sin\frac{\theta}{2} \end{pmatrix} \begin{pmatrix} 1 & 0 \\ 0 & -1 \end{pmatrix} \begin{pmatrix} \cos\frac{\theta}{2} \\ e^{i\phi}\sin\frac{\theta}{2} \end{pmatrix} = \cos^2\frac{\theta}{2} - \sin^2\frac{\theta}{2} = \cos\theta = r_z
```

**2. $X$ expectation value:**

```math
\langle\psi|X|\psi\rangle = \begin{pmatrix} \cos\frac{\theta}{2} & e^{-i\phi}\sin\frac{\theta}{2} \end{pmatrix} \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix} \begin{pmatrix} \cos\frac{\theta}{2} \\ e^{i\phi}\sin\frac{\theta}{2} \end{pmatrix} = (e^{i\phi} + e^{-i\phi})\cos\frac{\theta}{2}\sin\frac{\theta}{2} = (2\cos\phi)\left(\frac{1}{2}\sin\theta\right) = \sin\theta\cos\phi = r_x
```

**3. $Y$ expectation value:**

```math
\langle\psi|Y|\psi\rangle = \begin{pmatrix} \cos\frac{\theta}{2} & e^{-i\phi}\sin\frac{\theta}{2} \end{pmatrix} \begin{pmatrix} 0 & -i \\ i & 0 \end{pmatrix} \begin{pmatrix} \cos\frac{\theta}{2} \\ e^{i\phi}\sin\frac{\theta}{2} \end{pmatrix} = -i(e^{i\phi} - e^{-i\phi})\cos\frac{\theta}{2}\sin\frac{\theta}{2} = (2\sin\phi)\left(\frac{1}{2}\sin\theta\right) = \sin\theta\sin\phi = r_y
```

So the Bloch vector $\vec{r}$ is **not** an arbitrary drawing convention:

```math
\vec{r} = (\langle X \rangle, \langle Y \rangle, \langle Z \rangle)
```

Its three coordinates are literally the physical average measurement values of $X$, $Y$, and $Z$. Even better, you can check by multiplying out the $2\times 2$ matrix that the outer product projector $\rho = |\psi\rangle\langle\psi|$ equals:

```math
|\psi\rangle\langle\psi| = \frac{1}{2}\big(I + r_x X + r_y Y + r_z Z\big) = \frac{1}{2}(I + \vec{r}\cdot\vec{\sigma})
```

Now use $\mathrm{Tr}(X) = \mathrm{Tr}(Y) = \mathrm{Tr}(Z) = 0$ and $\mathrm{Tr}(\sigma_j \sigma_k) = 2\delta_{jk}$ to compute the overlap between two states $|\psi_1\rangle$ (Bloch vector $\vec{r}_1$) and $|\psi_2\rangle$ (Bloch vector $\vec{r}_2$):

```math
|\langle\psi_1|\psi_2\rangle|^2 = \mathrm{Tr}\!\big(|\psi_1\rangle\langle\psi_1|\,|\psi_2\rangle\langle\psi_2|\big) = \frac{1}{4}\mathrm{Tr}\!\big((I + \vec{r}_1\cdot\vec{\sigma})(I + \vec{r}_2\cdot\vec{\sigma})\big) = \frac{1 + \vec{r}_1 \cdot \vec{r}_2}{2}
```

Look at what this single formula reveals:
- When $|\psi_1\rangle$ and $|\psi_2\rangle$ are **orthogonal** in $\mathbb{C}^2$ ($\langle\psi_1|\psi_2\rangle = 0$), we must have $1 + \vec{r}_1 \cdot \vec{r}_2 = 0 \implies \vec{r}_1 \cdot \vec{r}_2 = -1 \implies \vec{r}_2 = -\vec{r}_1$! Orthogonal quantum states always sit at **opposite poles ($180^\circ$ apart)** on the Bloch sphere (`|0>` vs `|1>` on $\pm z$, `|+>` vs `|->` on $\pm x$, `|+i>` vs `|-i>` on $\pm y$).

### 2.4 Structure Theorems of Linear Operators (Hermitian, Unitary, Spectral, Commutators, SVD)

Let us prove the core matrix theorems that underpin both ZYZ and Cartan KAK synthesis (see N&C Sections 2.1.5 to 2.1.10, pp. 68 to 79).

#### 1. Unitary Matrices: Four Equivalent Definitions
For a $d \times d$ complex matrix $U$, the following four statements are equivalent:
1. $U^\dagger U = I_d$.
2. $U U^\dagger = I_d$ (i.e., $U^{-1} = U^\dagger$).
3. The columns of $U$ form an orthonormal basis of $\mathbb{C}^d$ ($\langle u_j | u_k \rangle = (U^\dagger U)_{jk} = \delta_{jk}$).
4. $U$ preserves vector norms: $\Vert U|v\rangle\Vert= \Vert|v\rangle\Vert$ for every $|v\rangle \in \mathbb{C}^d$.

**Eigenvalues and Determinant of a Unitary:**
If $U|v\rangle = \lambda|v\rangle$ with $|v\rangle \neq 0$, then:

```math
|\lambda|\,\||v\rangle\| = \|\lambda|v\rangle\| = \|U|v\rangle\| = \||v\rangle\| \implies |\lambda| = 1 \implies \lambda = e^{i\theta}
```

Since $\det(U) = \prod_{k=1}^d \lambda_k$, we get $|\det(U)| = \prod_{k=1}^d |\lambda_k| = 1$, so $\det(U) = e^{i\Phi}$ for $\Phi = \sum_k \theta_k \in \mathbb{R}$.

#### 2. Spectral Decomposition and Matrix Functions (N&C Box 2.2, p. 72; Section 2.1.8, p. 75)
A matrix $M$ is **normal** if $M^\dagger M = M M^\dagger$. Both Hermitian matrices ($H^\dagger = H$) and unitary matrices ($U^\dagger U = I = U U^\dagger$) are normal.

- **Spectral Theorem:** $M$ is normal if and only if there exists a unitary matrix $V$ (whose columns are orthonormal eigenvectors $|v_k\rangle$ of $M$) and a diagonal matrix $\Lambda = \mathrm{diag}(\lambda_1, \dots, \lambda_d)$ such that:

```math
M = V \Lambda V^\dagger = \sum_{k=1}^d \lambda_k |v_k\rangle\langle v_k|
```

- **Matrix Functions:** Given any scalar function $f(z)$ (such as $\exp(z)$, $\log(z)$, or $\sqrt{z}$) and a normal matrix $M = V \mathrm{diag}(\lambda_1, \dots, \lambda_d) V^\dagger$:

```math
f(M) = V \mathrm{diag}\!\big(f(\lambda_1), \dots, f(\lambda_d)\big) V^\dagger = \sum_{k=1}^d f(\lambda_k)|v_k\rangle\langle v_k|
```

Check consistency with the power series $e^M = \sum_{m=0}^\infty \frac{M^m}{m!}$: because $V^\dagger V = I$, $(V \Lambda V^\dagger)^m = V \Lambda^m V^\dagger$, so summing over $m$ transforms each eigenvalue $\lambda_k \mapsto e^{\lambda_k}$! In particular, if $H$ is Hermitian with real eigenvalues $E_k \in \mathbb{R}$, then $U = e^{-iH}$ has eigenvalues $e^{-iE_k}$ of modulus $1$, proving $e^{-iH}$ is always unitary!

#### 3. Commuting Hermitian Matrices and Simultaneous Diagonalization (N&C Theorem 2.2, p. 77)
Suppose $A$ and $B$ are both Hermitian ($A^\dagger = A, B^\dagger = B$) and they **commute**: $[A, B] = AB - BA = 0$.

- If every eigenvalue of $A$ is distinct ($a_1 < a_2 < \dots < a_d$), each eigenspace is 1-dimensional. Take any eigenvector $|v\rangle$ of $A$ ($A|v\rangle = a|v\rangle$) and apply $A$ to $B|v\rangle$:

```math
A(B|v\rangle) = (AB)|v\rangle = (BA)|v\rangle = B(a|v\rangle) = a(B|v\rangle)
```

So $B|v\rangle$ is *also* in the $a$-eigenspace of $A$! Since that eigenspace is 1-dimensional, $B|v\rangle$ must be a scalar multiple $b|v\rangle$, so $|v\rangle$ is automatically an eigenvector of $B$ too.
- **What if $A$ has repeated (degenerate) eigenvalues?** Suppose eigenvalue $a$ has multiplicity $m > 1$, spanning an $m$-dimensional subspace $V_a$. An eigen-solver running on $A$ alone can return *any* orthonormal basis of $V_a$, which need NOT diagonalize $B$! However, the equation $A(B|v\rangle) = a(B|v\rangle)$ still proves that **$B$ maps $V_a$ into $V_a$**! Therefore, projecting $B$ onto $V_a$ produces an $m \times m$ Hermitian matrix $B_a$ on $V_a$. Diagonalizing $B_a$ inside each degenerate block $V_a$ yields a single orthonormal basis that diagonalizes **both $A$ and $B$ simultaneously**!
- Furthermore, if $A$ and $B$ are **real symmetric** matrices ($A, B \in \mathbb{R}^{d\times d}, A^T = A, B^T = B, AB = BA$), `np.linalg.eigh` returns purely **real orthogonal** eigenvectors on $A$ and on each degenerate block $B_a$, guaranteeing a **real orthogonal** matrix $O \in O(d)$ ($O^T O = I_d$) that diagonalizes $A + iB$! Keep this result bookmarked: it is the exact secret weapon we will use in Sprint 3 to make two-qubit KAK immune to degenerate eigenvalues.

#### 4. Singular Value Decomposition (SVD) (N&C Section 2.1.10, pp. 78 to 79)
Unlike spectral decomposition (which requires square normal matrices), **every** $m \times n$ matrix $A$ (even non-square or singular) has an SVD:

```math
A = U \Sigma V^\dagger = \sum_{k=1}^{\min(m,n)} \sigma_k |u_k\rangle\langle v_k|
```

where $U \in U(m)$, $V \in U(n)$, and $\Sigma$ is diagonal with real non-negative **singular values** $\sigma_1 \ge \sigma_2 \ge \dots \ge 0$.
- The number of non-zero singular values equals $\mathrm{rank}(A)$.
- If $\mathrm{rank}(A) = 1$, then $\sigma_2 = \sigma_3 = \dots = 0$, so $A = \sigma_1 |u_1\rangle\langle v_1|$ is an exact single outer product! In Sprint 2 (`kronecker.py`), reshaping a tensor product $L = A_1 \otimes B_1$ turns it into a rank-1 matrix whose top singular vectors $|u_1\rangle, |v_1\rangle$ immediately recover $A_1$ and $B_1$ with zero division-by-zero risks.

### 2.5 Composite Systems, Tensor Products, Entanglement, and Endianness

#### Tensor Product Mechanics (N&C Section 2.1.7, pp. 71 to 75; Postulate 4, p. 94)
If qubit 0 lives in $\mathcal{H}_0 = \mathbb{C}^2$ with state $|a\rangle = a_0|0\rangle + a_1|1\rangle$ and qubit 1 lives in $\mathcal{H}_1 = \mathbb{C}^2$ with state $|b\rangle = b_0|0\rangle + b_1|1\rangle$, their joint product state in $\mathbb{C}^2 \otimes \mathbb{C}^2 \cong \mathbb{C}^4$ is:

```math
|a\rangle \otimes |b\rangle = \begin{pmatrix} a_0 \binom{b_0}{b_1} \\ a_1 \binom{b_0}{b_1} \end{pmatrix} = \begin{pmatrix} a_0 b_0 \\ a_0 b_1 \\ a_1 b_0 \\ a_1 b_1 \end{pmatrix} = a_0 b_0|00\rangle + a_0 b_1|01\rangle + a_1 b_0|10\rangle + a_1 b_1|11\rangle
```

Notice how to tell instantly whether a 2-qubit vector $|\psi\rangle = (\psi_{00}, \psi_{01}, \psi_{10}, \psi_{11})^T$ is a **product state** or **entangled**:
- If $|\psi\rangle = |a\rangle \otimes |b\rangle$, then $\psi_{00}\psi_{11} = (a_0 b_0)(a_1 b_1) = (a_0 b_1)(a_1 b_0) = \psi_{01}\psi_{10}$, so:

```math
\det\begin{pmatrix} \psi_{00} & \psi_{01} \\ \psi_{10} & \psi_{11} \end{pmatrix} = \psi_{00}\psi_{11} - \psi_{01}\psi_{10} = 0
```

- Conversely, if $\psi_{00}\psi_{11} - \psi_{01}\psi_{10} \neq 0$, no single-qubit states $|a\rangle, |b\rangle$ can ever factor $|\psi\rangle$, so $|\psi\rangle$ is **entangled**! For the Bell state $|\Phi^+\rangle = \frac{1}{\sqrt{2}}(|00\rangle + |11\rangle)$, the determinant is $\frac{1}{\sqrt{2}}\cdot\frac{1}{\sqrt{2}} - 0 = \frac{1}{2}$ (maximally entangled!).

#### Operator Kronecker Products (`np.kron`)
For $2 \times 2$ operators $A$ (acting on `q0`) and $B$ (acting on `q1`), their joint $4 \times 4$ matrix is:

```math
A \otimes B = \begin{pmatrix} A_{00} B & A_{01} B \\ A_{10} B & A_{11} B \end{pmatrix} = \begin{pmatrix} A_{00}B_{00} & A_{00}B_{01} & A_{01}B_{00} & A_{01}B_{01} \\ A_{00}B_{10} & A_{00}B_{11} & A_{01}B_{10} & A_{01}B_{11} \\ A_{10}B_{00} & A_{10}B_{01} & A_{11}B_{00} & A_{11}B_{01} \\ A_{10}B_{10} & A_{10}B_{11} & A_{11}B_{10} & A_{11}B_{11} \end{pmatrix}
```

Key algebraic rules (verify each using the block matrix above):
1. **Mixed-product rule:** $(A \otimes B)(C \otimes D) = (AC) \otimes (BD)$. *(Local gates on `q0` and `q1` multiply independently on their own wires!)*
2. **Adjoint and inverse:** $(A \otimes B)^\dagger = A^\dagger \otimes B^\dagger$ and $(A \otimes B)^{-1} = A^{-1} \otimes B^{-1}$. *(Hence the tensor product of two unitaries is unitary!)*
3. **Trace:** $\mathrm{Tr}(A \otimes B) = \mathrm{Tr}(A)\mathrm{Tr}(B)$.
4. **Determinant (for $2\times 2$ matrices $A, B$):** $\det(A \otimes B) = (\det A)^2 (\det B)^2$. *(In general, for $m\times m$ $A$ and $n\times n$ $B$, $\det(A\otimes B) = (\det A)^n (\det B)^m$. Notice that if $A, B \in SU(2)$, then $\det(A \otimes B) = 1^2 \cdot 1^2 = +1$, so $SU(2) \otimes SU(2)$ sits strictly inside $SU(4)$!)*

#### Big-Endian vs Little-Endian Indexing Side by Side

| Qubit values (`q0`, `q1`) | Big-Endian State `|q0 q1>` (Our Repo, N&C, Cirq) | Matrix Row/Col Index | Little-Endian State `|q1 q0>` (Qiskit) | Qiskit Row/Col Index |
| :---: | :---: | :---: | :---: | :---: |
| `q0 = 0, q1 = 0` | `|00>` | `0` | `|00>` | `0` |
| `q0 = 0, q1 = 1` | `|01>` | `1` | `|10>` | `2` |
| `q0 = 1, q1 = 0` | `|10>` | `2` | `|01>` | `1` |
| `q0 = 1, q1 = 1` | `|11>` | `3` | `|11>` | `3` |

Notice that converting any 2-qubit matrix between big-endian and little-endian simply swaps basis indices `1` and `2`, which is conjugation by `SWAP`:

```math
U_{\text{little}} = \text{SWAP} \cdot U_{\text{big}} \cdot \text{SWAP}
```

In particular, `SWAP @ CNOT @ SWAP == CNOT_10`! That is why mixing conventions silently flips the control and target wires of every CNOT in your circuit.

---

## Chapter 3: Lie Algebra of Single-Qubit Rotations and Multi-Qubit Gate Identities

For textbook accompaniment, see N&C Sections 4.2 and 4.3 (pp. 174 to 184).

### 3.1 The Pauli Algebra and Matrix Exponential Derivation

The three Pauli matrices $X, Y, Z$ satisfy two fundamental algebraic laws:
1. **Involution:** $X^2 = Y^2 = Z^2 = I_2$.
2. **Cyclic multiplication and anti-commutation:**

```math
XY = iZ = -YX, \qquad YZ = iX = -ZY, \qquad ZX = iY = -XZ
```

We can write both laws in one compact equation using $\sigma_1 = X, \sigma_2 = Y, \sigma_3 = Z$:

```math
\sigma_j \sigma_k = \delta_{jk} I_2 + i \sum_{\ell=1}^3 \varepsilon_{jk\ell}\,\sigma_\ell
```

where $\varepsilon_{jk\ell}$ is $+1$ for even permutations of $(1, 2, 3)$, $-1$ for odd permutations, and $0$ if any index repeats.

Now pick **any** 3D real unit vector $\hat{n} = (n_x, n_y, n_z)$ with $n_x^2 + n_y^2 + n_z^2 = 1$, and form the operator $\hat{n}\cdot\vec{\sigma} = n_x X + n_y Y + n_z Z$. Square it:

```math
(\hat{n}\cdot\vec{\sigma})^2 = n_x^2 X^2 + n_y^2 Y^2 + n_z^2 Z^2 + n_x n_y(XY + YX) + n_y n_z(YZ + ZY) + n_z n_x(ZX + XZ)
```

Because $XY + YX = 0$, $YZ + ZY = 0$, and $ZX + XZ = 0$, **all six cross terms cancel identically**, leaving:

```math
(\hat{n}\cdot\vec{\sigma})^2 = (n_x^2 + n_y^2 + n_z^2) I_2 = I_2
```

Consequently, all even powers are $(\hat{n}\cdot\vec{\sigma})^{2m} = I_2$ and all odd powers are $(\hat{n}\cdot\vec{\sigma})^{2m+1} = \hat{n}\cdot\vec{\sigma}$. Plugging into the matrix exponential Taylor series gives the exact **axis-angle rotation formula** (N&C Eq. 4.8, p. 175):

```math
R_{\hat{n}}(\theta) = \exp\!\left(-i\frac{\theta}{2}\,\hat{n}\cdot\vec{\sigma}\right) = \sum_{k=0}^\infty \frac{(-i\theta/2)^k}{k!}(\hat{n}\cdot\vec{\sigma})^k = \cos\frac{\theta}{2}\,I_2 - i\sin\frac{\theta}{2}\,(\hat{n}\cdot\vec{\sigma})
```

Setting $\hat{n}$ to $(1,0,0)$, $(0,1,0)$, and $(0,0,1)$ immediately yields `rx(theta)`, `ry(theta)`, and `rz(theta)` in `gates.py`!

### 3.2 Proof That $R_{\hat{n}}(\theta)$ Rotates the Bloch Vector by $\theta$ (and the Double Cover $SU(2) \to SO(3)$)

Let us prove directly why the $\theta/2$ in $R_z(\theta) = \mathrm{diag}(e^{-i\theta/2}, e^{i\theta/2})$ produces a **full angle $\theta$** rotation on the 3D Bloch sphere!

Apply $R_z(\theta)$ to an arbitrary Bloch state $|\psi\rangle = \cos\frac{\vartheta}{2}|0\rangle + e^{i\varphi}\sin\frac{\vartheta}{2}|1\rangle$:

```math
R_z(\theta)|\psi\rangle = e^{-i\theta/2}\cos\frac{\vartheta}{2}|0\rangle + e^{i\theta/2} e^{i\varphi}\sin\frac{\vartheta}{2}|1\rangle
```

Factor $e^{-i\theta/2}$ out of both terms:

```math
R_z(\theta)|\psi\rangle = e^{-i\theta/2}\left(\cos\frac{\vartheta}{2}|0\rangle + e^{i(\varphi + \theta)}\sin\frac{\vartheta}{2}|1\rangle\right)
```

Drop the unobservable global phase $e^{-i\theta/2}$: the polar angle $\vartheta$ is unchanged, while the azimuthal angle $\varphi$ has increased by **$+\theta$**! On the Bloch sphere:

```math
(r_x, r_y, r_z) = (\sin\vartheta\cos\varphi, \sin\vartheta\sin\varphi, \cos\vartheta) \;\longmapsto\; (\sin\vartheta\cos(\varphi+\theta), \sin\vartheta\sin(\varphi+\theta), \cos\vartheta)
```

which is the exact 3D rotation matrix around the $z$-axis by angle $\theta$:

```math
\mathcal{R}_z(\theta) = \begin{pmatrix} \cos\theta & -\sin\theta & 0 \\ \sin\theta & \cos\theta & 0 \\ 0 & 0 & 1 \end{pmatrix} \in SO(3)
```

More generally, conjugating $\vec{r}\cdot\vec{\sigma}$ by $R_{\hat{n}}(\theta)$ rotates $\vec{r}$ according to **Rodrigues' 3D rotation formula**:

```math
R_{\hat{n}}(\theta)\,(\vec{r}\cdot\vec{\sigma})\,R_{\hat{n}}(\theta)^\dagger = \vec{r}'\cdot\vec{\sigma}, \qquad \vec{r}' = (\cos\theta)\vec{r} + (1 - \cos\theta)(\hat{n}\cdot\vec{r})\hat{n} + (\sin\theta)(\hat{n}\times\vec{r})
```

**The Spinor Double Cover ($SU(2) / \lbrace\pm I\rbrace\cong SO(3)$):**
- Set $\theta = 2\pi$ ($360^\circ$ rotation on the Bloch sphere): $\vec{r}' = \vec{r}$ (every 3D Bloch vector returns to where it started), **yet** the $2\times 2$ unitary matrix is:

```math
R_{\hat{n}}(2\pi) = \cos(\pi) I_2 - i\sin(\pi)(\hat{n}\cdot\vec{\sigma}) = -I_2
```

- It takes a $\theta = 4\pi$ ($720^\circ$) rotation for $R_{\hat{n}}(4\pi) = +I_2$!
- Every 3D rotation $\mathcal{R} \in SO(3)$ corresponds to **two** matrices $+V$ and $-V$ in $SU(2)$. If you only care about equivalence up to global phase, $+V$ and $-V$ represent the same single-qubit gate. If you also track exact global phase $\alpha$ (as our `decompose_zyz` does!), shifting any rotation parameter by $2\pi$ flips $+V \to -V = e^{i\pi} V$, which is why `_wrap_pi_with_phase` adds $\pi$ to `alpha`.

### 3.3 Algebraic Proofs of Multi-Qubit Circuit Identities

Instead of multiplying $4\times 4$ tables blindly, professional quantum developers prove multi-qubit identities in one line using **projector decomposition**:

```math
\text{CNOT}_{0\to 1} = |0\rangle\langle 0| \otimes I_2 + |1\rangle\langle 1| \otimes X, \qquad \text{CZ} = |0\rangle\langle 0| \otimes I_2 + |1\rangle\langle 1| \otimes Z
```

#### Identity 1: Converting CZ to CNOT (`test_conventions.py` and `test_sprint1.py`)
Conjugate $\text{CZ}$ by $I_2 \otimes H$ and apply the mixed-product rule $(A\otimes B)(C\otimes D) = (AC)\otimes(BD)$:

```math
(I_2 \otimes H)\,\text{CZ}\,(I_2 \otimes H) = |0\rangle\langle 0| \otimes \underbrace{(H I_2 H)}_{H^2 = I_2} + |1\rangle\langle 1| \otimes \underbrace{(H Z H)}_{X} = |0\rangle\langle 0| \otimes I_2 + |1\rangle\langle 1| \otimes X = \text{CNOT}_{0\to 1}
```

#### Identity 2: Reversing CNOT Direction via Hadamards (Phase Kickback, N&C Exercise 4.20)
Conjugate $\text{CNOT}_{0\to 1}$ by $H \otimes H$. Recall $H|0\rangle = |+\rangle$, $H|1\rangle = |-\rangle$, $H I_2 H = I_2$, and $H X H = Z$:

```math
(H \otimes H)\,\text{CNOT}_{0\to 1}\,(H \otimes H) = |+\rangle\langle +| \otimes I_2 + |-\rangle\langle -| \otimes Z
```

Now write $I_2 = |0\rangle\langle 0| + |1\rangle\langle 1|$ and $Z = |0\rangle\langle 0| - |1\rangle\langle 1|$, and regroup by the second qubit:

```math
= \big(|+\rangle\langle +| + |-\rangle\langle -|\big) \otimes |0\rangle\langle 0| + \big(|+\rangle\langle +| - |-\rangle\langle -|\big) \otimes |1\rangle\langle 1| = I_2 \otimes |0\rangle\langle 0| + X \otimes |1\rangle\langle 1| = \text{CNOT}_{1\to 0}
```

#### Identity 3: Corollary 4.2 ($U = e^{i\alpha} A X B X C$ with $ABC = I$) and Controlled-$U$ (N&C pp. 176 and 180)
Why did Nielsen and Chuang prove Theorem 4.1 (ZYZ) right before Controlled-$U$? Because $X R_y(\theta) X = R_y(-\theta)$ and $X R_z(\theta) X = R_z(-\theta)$ (since $XYX = -Y$ and $XZX = -Z$!). Given $U = e^{i\alpha} R_z(\beta) R_y(\gamma) R_z(\delta)$, define:

```math
A = R_z(\beta) R_y\!\left(\frac{\gamma}{2}\right), \qquad B = R_y\!\left(-\frac{\gamma}{2}\right) R_z\!\left(-\frac{\delta + \beta}{2}\right), \qquad C = R_z\!\left(\frac{\delta - \beta}{2}\right)
```

Check both cases of a circuit that applies $C$ on target, CNOT, $B$ on target, CNOT, $A$ on target, and phase $\mathrm{diag}(1, e^{i\alpha})$ on control:
- **When control is $|0\rangle$:** Both CNOTs do nothing! Target receives $A B C = R_z(\beta) R_y(\gamma/2) R_y(-\gamma/2) R_z(-(\delta+\beta)/2) R_z((\delta-\beta)/2) = R_z(\beta) R_z(-\beta) = I_2$!
- **When control is $|1\rangle$:** Both CNOTs apply $X$ to target, and control picks up $e^{i\alpha}$! Target receives:

```math
e^{i\alpha} A (X B X) C = e^{i\alpha} R_z(\beta) R_y\!\left(\frac{\gamma}{2}\right) \left[R_y\!\left(+\frac{\gamma}{2}\right) R_z\!\left(+\frac{\delta+\beta}{2}\right)\right] R_z\!\left(\frac{\delta-\beta}{2}\right) = e^{i\alpha} R_z(\beta) R_y(\gamma) R_z(\delta) = U
```

That builds **any** two-qubit Controlled-$U$ gate using **at most 2 CNOTs**! (Consistent with our Section 1.3 parameter count and our Weyl chamber table where $CR_z(\theta)$ uses 2 CNOTs.)

---

## Chapter 4: Phase Equivalence, Matrix Norms, and Error Propagation Proofs

For accompanying textbook sections, see N&C Section 2.2.7 (p. 93) and Section 4.5.3 (pp. 194 to 195, Box 4.1).

### 4.1 Global Phase Invariance vs Observable Relative Phase

Why can we never measure global phase $e^{i\phi}$ on a unitary $U$?
Suppose circuit 1 implements $U$ and circuit 2 implements $\tilde{U} = e^{-i\phi} U$. For *any* initial state $|\psi\rangle$, circuit 2 outputs $|\tilde{\psi}'\rangle = e^{-i\phi} U|\psi\rangle = e^{-i\phi}|\psi'\rangle$. Under *any* quantum measurement (projective basis $\lbrace|m\rangle\rbrace$ or general POVM $\lbrace E_m\rbrace$), the probability of outcome $m$ is:

```math
\tilde{p}(m) = \langle\tilde{\psi}'| E_m |\tilde{\psi}'\rangle = \big(e^{+i\phi}\langle\psi'|\big) E_m \big(e^{-i\phi}|\psi'\rangle\big) = e^{i(\phi - \phi)} \langle\psi'|E_m|\psi'\rangle = p(m)
```

Mathematically, physical quantum gates do not live in $U(d)$; they live in the **projective unitary group** $PU(d) = U(d) / U(1) \cong SU(d) / \mathbb{Z}_d$, where matrices $U \sim e^{i\phi} U$ are identified as the exact same physical transformation.

*(Caution on controlled subunits: if $U$ is embedded inside a larger circuit as a **controlled-$U$** gate $|0\rangle\langle 0|\otimes I + |1\rangle\langle 1|\otimes U$, then $U$'s global phase $e^{i\alpha}$ becomes a **relative phase** between control $|0\rangle$ and control $|1\rangle$! That is why our `Circuit` class stores `global_phase = alpha` explicitly rather than throwing `alpha` away, so if Stage 2 embeds a 1Q or 2Q block inside a controlled multi-qubit recursion, we still know the exact phase $\alpha$!)*

### 4.2 Spectral Norm vs Frobenius Norm vs Process Fidelity

Three error metrics appear across quantum synthesis literature. Here is how they relate mathematically so you never confuse them when reading papers:

**1. Spectral (Operator) Norm $\Vert A\Vert_2$ (N&C Eq. 4.61):**

```math
E(U, V) = \|U - V\|_2 = \max_{\||\psi\rangle\| = 1} \|(U - V)|\psi\rangle\| = \sigma_{\max}(U - V)
```

**2. Frobenius Norm $\Vert A\Vert_F$ (used in `validation.py` and `metrics.py`):**

```math
\|A\|_F = \sqrt{\mathrm{Tr}(A^\dagger A)} = \sqrt{\sum_{i,j} |A_{ij}|^2} = \sqrt{\sum_{k=1}^d \sigma_k^2(A)}
```

Because $\sigma_{\max}^2 \le \sum_{k=1}^d \sigma_k^2 \le d\,\sigma_{\max}^2$, the two norms satisfy the tight sandwich inequality:

```math
\|A\|_2 \le \|A\|_F \le \sqrt{d}\,\|A\|_2
```

For Stage 1 ($d \in \lbrace 2, 4\rbrace$), $\sqrt{d} \in \lbrace \sqrt{2}, 2\rbrace$, so $\Vert A\Vert_2$ and $\Vert A\Vert_F$ agree within a factor of 2, and proving $\Vert U - e^{i\phi^*}\tilde{U}\Vert_F < 10^{-8}$ **strictly implies** $E(U, e^{i\phi^*}\tilde{U}) < 10^{-8}$.

**3. Hilbert-Schmidt Process Fidelity $F_{\text{pro}}(U, \tilde{U})$ (used in Stage 2 numerical synthesis like SQUANDER):**

```math
F_{\text{pro}}(U, \tilde{U}) = \frac{|\mathrm{Tr}(\tilde{U}^\dagger U)|^2}{d^2} \in [0, 1]
```

Let us derive the exact algebraic equation linking our `phase_aligned_frobenius_error` $E_{\text{Frob}}$ to $|\mathrm{Tr}(\tilde{U}^\dagger U)|$ when $U, \tilde{U} \in U(d)$. Recall from our trace derivation:

```math
E_{\text{Frob}}^2(U, \tilde{U}) = \min_\phi \|U - e^{i\phi}\tilde{U}\|_F^2 = \underbrace{\mathrm{Tr}(U^\dagger U)}_{d} + \underbrace{\mathrm{Tr}(\tilde{U}^\dagger \tilde{U})}_{d} - 2\max_\phi \mathrm{Re}\!\left(e^{-i\phi}\mathrm{Tr}(\tilde{U}^\dagger U)\right)
```

The maximum of $\mathrm{Re}(e^{-i\phi} w)$ over $\phi$ is $|w| = |\mathrm{Tr}(\tilde{U}^\dagger U)|$ achieved at $e^{i\phi^*} = w / |w|$. Therefore:

```math
E_{\text{Frob}}(U, \tilde{U}) = \sqrt{2d - 2|\mathrm{Tr}(\tilde{U}^\dagger U)|}
```

Check on $U = R_y(\varepsilon)$ vs $I_2$ ($d = 2$): $\mathrm{Tr}(I_2^\dagger R_y(\varepsilon)) = 2\cos(\varepsilon/2)$, so:

```math
E_{\text{Frob}}(I_2, R_y(\varepsilon)) = \sqrt{4 - 4\cos(\varepsilon/2)} = \sqrt{8\sin^2(\varepsilon/4)} = 2\sqrt{2}\,\left|\sin\frac{\varepsilon}{4}\right|
```

Look at `tests/test_sprint1.py` line 92: `assert np.isclose(err_ab, 2.0 * np.sqrt(2.0) * np.sin(eps / 4.0), atol=1e-14)`. That test checks this exact closed-form identity.

### 4.3 Proof of Physical Measurement Error Bound and Multi-Gate Error Accumulation (N&C Box 4.1, p. 195)

Why is $10^{-8}$ error safe inside a multi-gate circuit?

#### Proof 1: $|P_U - P_V| \le 2\Vert U - V\Vert_2$
Let $E_m$ be any POVM measurement operator ($0 \le E_m \le I$, so $\Vert E_m\Vert_2 \le 1$), $|\psi\rangle$ be any normalized state, and $|\Delta\rangle = (U - V)|\psi\rangle$ (so $\Vert|\Delta\rangle\Vert\le \Vert U - V\Vert_2$). Rewrite the probability difference by adding and subtracting $\langle\psi|U^\dagger E_m V|\psi\rangle$:

```math
|P_U - P_V| = \big|\langle\psi|U^\dagger E_m U|\psi\rangle - \langle\psi|V^\dagger E_m V|\psi\rangle\big| = \big|\langle\psi|U^\dagger E_m |\Delta\rangle + \langle\Delta| E_m V|\psi\rangle\big|
```

By the triangle inequality and Cauchy-Schwarz ($|\langle a|b\rangle| \le \Vert|a\rangle\Vert\,\Vert|b\rangle\Vert$):

```math
|P_U - P_V| \le \|E_m U|\psi\rangle\|\,\||\Delta\rangle\| + \||\Delta\rangle\|\,\|E_m V|\psi\rangle\| \le 1 \cdot \||\Delta\rangle\| + \||\Delta\rangle\| \cdot 1 = 2\||\Delta\rangle\| \le 2\|U - V\|_2
```

#### Proof 2: Errors Add at Most Linearly Across $m$ Gates
For two gates, add and subtract $U_2 V_1$:

```math
\|U_2 U_1 - V_2 V_1\|_2 = \|U_2(U_1 - V_1) + (U_2 - V_2)V_1\|_2 \le \|U_2(U_1 - V_1)\|_2 + \|(U_2 - V_2)V_1\|_2
```

Because multiplying by a unitary matrix $U_2$ or $V_1$ preserves vector lengths, $\Vert U_2 A\Vert_2 = \Vert A\Vert_2$ and $\Vert B V_1\Vert_2 = \Vert B\Vert_2$. Thus:

```math
\|U_2 U_1 - V_2 V_1\|_2 \le \|U_1 - V_1\|_2 + \|U_2 - V_2\|_2
```

By induction over $m$ gates, $\Vert U_m\cdots U_1 - V_m\cdots V_1\Vert_2 \le \sum_{j=1}^m \Vert U_j - V_j\Vert_2$. Even if a Stage 2 circuit chains 1,000 synthesized subblocks each accurate to $10^{-13}$, total circuit error remains below $10^{-10}$!

---

## Chapter 5: Deep Theory of SU(2), ZYZ Synthesis, Numerical Stability, and Haar Measure

For further background reading, see N&C Section 4.2 (pp. 174 to 177, Theorem 4.1) and F. Mezzadri, *Notices of the AMS* 54(5), 592-604 (2007).

### 5.1 Algebraic Structure of $SU(2)$ and the 3-Sphere $S^3$

Before proving ZYZ decomposition, let us derive the exact structure of every $2 \times 2$ special unitary matrix $V \in SU(2)$ from scratch.

Write an arbitrary $2 \times 2$ complex matrix:

```math
V = \begin{pmatrix} a & c \\ b & d \end{pmatrix}, \qquad a, b, c, d \in \mathbb{C}
```

Suppose $V \in SU(2)$, meaning $V^\dagger V = I_2$ and $\det(V) = ad - bc = 1$. Since $V^{-1} = V^\dagger$, equate the standard $2\times 2$ matrix inverse formula with the conjugate transpose:

```math
V^{-1} = \frac{1}{\det(V)}\begin{pmatrix} d & -c \\ -b & a \end{pmatrix} = \begin{pmatrix} d & -c \\ -b & a \end{pmatrix} \quad \stackrel{!}{=} \quad V^\dagger = \begin{pmatrix} a^* & b^* \\ c^* & d^* \end{pmatrix}
```

Comparing entry by entry immediately forces $d = a^*$ and $c = -b^*$, and plugging those back into $\det(V) = 1$ gives $a a^* - b(-b^*) = |a|^2 + |b|^2 = 1$! Therefore, **every matrix in $SU(2)$ has the exact Cayley-Klein form**:

```math
V = \begin{pmatrix} a & -b^* \\ b & a^* \end{pmatrix}, \qquad |a|^2 + |b|^2 = 1
```

Write $a = x_0 + i x_1$ and $b = x_2 + i x_3$ in real and imaginary parts. Then $|a|^2 + |b|^2 = x_0^2 + x_1^2 + x_2^2 + x_3^2 = 1$, proving geometrically that the Lie group $SU(2)$ is the **unit 3-sphere $S^3$ inside $\mathbb{R}^4$**!

### 5.2 Complete Derivation and 3D Geometric Intuition of ZYZ Euler Decomposition

#### Geometric Intuition on the Bloch Sphere
Why can $R_z(\beta) R_y(\gamma) R_z(\delta)$ implement **every** 3D rotation $\mathcal{R} \in SO(3)$ of the Bloch sphere?
Think about tracking where a 3D rigid-body rotation sends the north pole $\hat{z}$ and the prime meridian $\hat{x}$:
1. Suppose the target 3D rotation moves the north pole $\hat{z} = (0, 0, 1)$ to some unit vector $\hat{n}' = (\sin\gamma\cos\beta, \sin\gamma\sin\beta, \cos\gamma)$ at spherical polar angle $\gamma \in [0, \pi]$ and azimuth $\beta \in (-\pi, \pi]$.
2. Notice that $\mathcal{R}_y(\gamma)$ tilts $\hat{z}$ down into the $xz$-plane to $(\sin\gamma, 0, \cos\gamma)$, and then $\mathcal{R}_z(\beta)$ swings it around the $z$-axis to $(\sin\gamma\cos\beta, \sin\gamma\sin\beta, \cos\gamma) = \hat{n}'$!
3. Therefore, $\mathcal{R}_y(-\gamma)\mathcal{R}_z(-\beta)\mathcal{R}$ is a 3D rotation that **leaves the north pole $\hat{z}$ fixed**! Any 3D rotation that leaves the $z$-axis fixed can only be a spin around the $z$-axis by some angle $\delta$, i.e. $\mathcal{R}_z(\delta)$!
4. Multiplying back gives $\mathcal{R} = \mathcal{R}_z(\beta)\mathcal{R}_y(\gamma)\mathcal{R}_z(\delta)$. Lifting from $SO(3)$ to $U(2)$ simply restores the overall complex phase $e^{i\alpha}$!

#### Exact Constructive Algebraic Proof (Used Directly in `zyz.py`)
Let $U \in U(2)$ be any $2 \times 2$ unitary matrix:

**Step 1. Project $U \in U(2)$ onto $V \in SU(2)$:**

Since $|\det(U)| = 1$, write $\det(U) = e^{i\Phi}$ where $\Phi = \mathrm{atan2}(\mathrm{Im}\det U, \mathrm{Re}\det U) \in (-\pi, \pi]$. Define:

```math
\alpha = \frac{\Phi}{2} \in \left(-\frac{\pi}{2}, \frac{\pi}{2}\right], \qquad V = e^{-i\alpha} U
```

Because $\det(c A) = c^2 \det(A)$ for any $2 \times 2$ matrix $A$, we have:

```math
\det(V) = (e^{-i\alpha})^2 \det(U) = e^{-i\Phi} e^{i\Phi} = +1
```

*(Notice why computing $\alpha = \frac{1}{2}\mathrm{angle}(\det U)$ and $V = e^{-i\alpha} U$ is cleaner and safer than `U / np.sqrt(det)`: `np.angle` explicitly selects the principal branch in $(-\pi, \pi]$ and immediately gives us the real scalar angle `alpha` needed by `Circuit.global_phase`!)*

**Step 2. Parameterize $V \in SU(2)$ in Polar Coordinates:**

By Section 5.1, $V$ has the Cayley-Klein form:

```math
V = \begin{pmatrix} v_{00} & -v_{10}^* \\ v_{10} & v_{00}^* \end{pmatrix}, \qquad |v_{00}|^2 + |v_{10}|^2 = 1
```

Since $|v_{00}| \ge 0$ and $|v_{10}| \ge 0$ satisfy $|v_{00}|^2 + |v_{10}|^2 = 1$, there exists a unique angle $\gamma/2 \in [0, \pi/2]$ (so $\gamma \in [0, \pi]$) such that:

```math
|v_{00}| = \cos\frac{\gamma}{2}, \qquad |v_{10}| = \sin\frac{\gamma}{2} \quad \implies \quad \gamma = 2\mathrm{atan2}\!\big(|v_{10}|, |v_{00}|\big)
```

**Step 3. Match Phases Against $R_z(\beta) R_y(\gamma) R_z(\delta)$:**

Multiply out the three rotation matrices explicitly:

```math
R_z(\beta) R_y(\gamma) R_z(\delta) = \begin{pmatrix} e^{-i\beta/2} & 0 \\ 0 & e^{i\beta/2} \end{pmatrix} \begin{pmatrix} \cos\frac{\gamma}{2} & -\sin\frac{\gamma}{2} \\ \sin\frac{\gamma}{2} & \cos\frac{\gamma}{2} \end{pmatrix} \begin{pmatrix} e^{-i\delta/2} & 0 \\ 0 & e^{i\delta/2} \end{pmatrix} = \begin{pmatrix} e^{-i(\beta + \delta)/2}\cos\frac{\gamma}{2} & -e^{-i(\beta - \delta)/2}\sin\frac{\gamma}{2} \\ e^{i(\beta - \delta)/2}\sin\frac{\gamma}{2} & e^{i(\beta + \delta)/2}\cos\frac{\gamma}{2} \end{pmatrix}
```

Compare the first column $(v_{00}, v_{10})^T$ with the polar forms $v_{00} = |v_{00}| e^{i\arg(v_{00})}$ and $v_{10} = |v_{10}| e^{i\arg(v_{10})}$:

- When both $|v_{00}| > 0$ and $|v_{10}| > 0$ ($0 < \gamma < \pi$), both complex phases are uniquely defined:

```math
-\frac{\beta + \delta}{2} = \arg(v_{00}), \qquad \frac{\beta - \delta}{2} = \arg(v_{10})
```

Solving this $2 \times 2$ linear system gives:

```math
\beta = -\arg(v_{00}) + \arg(v_{10}), \qquad \delta = -\arg(v_{00}) - \arg(v_{10})
```

- Because $V \in SU(2)$ already enforces $v_{01} = -v_{10}^*$ and $v_{11} = v_{00}^*$, the second column of $R_z(\beta) R_y(\gamma) R_z(\delta)$ matches $V$ automatically. Multiplying by $e^{i\alpha}$ recovers $U = e^{i\alpha} R_z(\beta) R_y(\gamma) R_z(\delta)$ identically.

### 5.3 Three Worked Hand Calculations (Covering Every Code Branch)

#### Worked Example A (General Branch $0 < \gamma < \pi$): Hadamard Gate $H$

```math
H = \frac{1}{\sqrt{2}}\begin{pmatrix} 1 & 1 \\ 1 & -1 \end{pmatrix}
```

**1.** $\det(H) = -\frac{1}{2} - \frac{1}{2} = -1$. In NumPy, `np.angle(-1 + 0j) = +pi`, so $\alpha = \pi/2$ and $e^{-i\alpha} = -i$.

**2.** Compute $V = -iH$:

```math
V = -iH = \frac{1}{\sqrt{2}}\begin{pmatrix} -i & -i \\ -i & +i \end{pmatrix}
```

Check $\det(V) = \frac{1}{2}((-i)(+i) - (-i)(-i)) = \frac{1}{2}(1 - (-1)) = +1$.

**3.** $|v_{00}| = 1/\sqrt{2}$ and $|v_{10}| = 1/\sqrt{2}$, so $\gamma = 2\mathrm{atan2}(1/\sqrt{2}, 1/\sqrt{2}) = \pi/2$.

**4.** $\arg(v_{00}) = \arg(-i/\sqrt{2}) = -\pi/2$ and $\arg(v_{10}) = \arg(-i/\sqrt{2}) = -\pi/2$.

**5.** `half_sum = -(-pi/2) = +pi/2`, `half_diff = -pi/2`, so $\beta = 0$ and $\delta = \pi$.

Verify against our CLI output: `synthesize.py --gate H` prints `00: RZ(pi)` then `01: RY(pi/2)`, meaning `delta = pi` acts first in time, followed by `gamma = pi/2`, with `beta = 0` pruned. Matrix product check:

```math
e^{i\pi/2} R_y(\pi/2) R_z(\pi) = i \cdot \frac{1}{\sqrt{2}}\begin{pmatrix}1 & -1 \\ 1 & 1\end{pmatrix}\begin{pmatrix}-i & 0 \\ 0 & i\end{pmatrix} = \frac{1}{\sqrt{2}}\begin{pmatrix}1 & 1 \\ 1 & -1\end{pmatrix} = H
```

Note that order matters: reversing the two gates to $e^{i\pi/2} R_z(\pi) R_y(\pi/2)$ does not equal $H$.

#### Worked Example B (Gimbal Lock at $\gamma = 0$): Phase Gate $T$

```math
T = \begin{pmatrix} 1 & 0 \\ 0 & e^{i\pi/4} \end{pmatrix}
```

**1.** $\det(T) = e^{i\pi/4} \implies \alpha = \pi/8$.

**2.** Compute $V = e^{-i\pi/8} T$:

```math
V = e^{-i\pi/8} T = \begin{pmatrix} e^{-i\pi/8} & 0 \\ 0 & e^{i\pi/8} \end{pmatrix}
```

**3.** $|v_{00}| = 1$, $|v_{10}| = 0 < 10^{-12}$, so this enters the `abs_v10 < tol` branch.

**4.** Sets $\gamma = 0$, $\delta = 0$, and $\beta = -2\arg(e^{-i\pi/8}) = +\pi/4$.

**5.** Emits a 1-gate circuit `[RZ(pi/4)]` with `global_phase = pi/8`. Check: $e^{i\pi/8} R_z(\pi/4) = T$ identically.

#### Worked Example C (Gimbal Lock at $\gamma = \pi$): Pauli $X$ Gate

```math
X = \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix}
```

**1.** $\det(X) = -1 \implies \alpha = \pi/2$ and $e^{-i\alpha} = -i$.

**2.** Compute $V = -iX$:

```math
V = -iX = \begin{pmatrix} 0 & -i \\ -i & 0 \end{pmatrix}
```

**3.** $|v_{00}| = 0 < 10^{-12}$, $|v_{10}| = 1$, so this enters the `abs_v00 < tol` branch.

**4.** Sets $\gamma = \pi$, $\delta = 0$, and $\beta = 2\arg(-i) = 2(-\pi/2) = -\pi$.

**5.** `_wrap_pi_with_phase(-pi)` wraps $-\pi \to +\pi$ ($k = -1$, odd) and adds $+\pi$ to $\alpha$: $\alpha = \pi/2 + \pi \to -\pi/2$ after wrapping.

**6.** Check exact matrix with global phase:

```math
e^{-i\pi/2} R_z(\pi) R_y(\pi) R_z(0) = (-i)\begin{pmatrix} -i & 0 \\ 0 & i \end{pmatrix}\begin{pmatrix} 0 & -1 \\ 1 & 0 \end{pmatrix} = (-i)\begin{pmatrix} 0 & i \\ i & 0 \end{pmatrix} = \begin{pmatrix} 0 & 1 \\ 1 & 0 \end{pmatrix} = X
```

Exact match down to the sign.

### 5.4 Rigorous IEEE-754 Floating-Point Stability Analysis (`arccos` vs `atan2`)

Why do naive textbook implementations that write `gamma = 2 * np.arccos(abs(v[0, 0]))` lose half of their numerical precision near $\gamma = 0$?

In IEEE-754 double precision (`float64`), any real number near $1$ is stored with a 53-bit significand (machine epsilon $\epsilon_{\text{mach}} = 2^{-52} \approx 2.22 \times 10^{-16}$). Look at two separate disasters that hit $\arccos(|v_{00}|)$ when $\gamma$ is small:

**1. Catastrophic representation loss inside $\cos(\gamma/2)$:**

```math
\cos\frac{\gamma}{2} = 1 - \frac{\gamma^2}{8} + \frac{\gamma^4}{384} - \cdots
```

Whenever $\frac{\gamma^2}{8} < \frac{1}{2}\epsilon_{\text{mach}} \approx 1.11 \times 10^{-16}$, i.e., for **every angle $|\gamma| < 3 \times 10^{-8}$**, floating-point arithmetic rounds $1 - \gamma^2/8$ to **literally `1.0`**, so $\arccos(|v_{00}|)$ returns exact `0.0`. Even for $\gamma = 10^{-5}$, $\gamma^2/8 \approx 1.25 \times 10^{-11}$ has already thrown away 11 of the 16 decimal digits of precision.

**2. Derivative blowup (infinite condition number at $x = 1$):**

By calculus, if $x = |v_{00}|$ has rounding error $\Delta x \sim \epsilon_{\text{mach}}$, the error in $\gamma = 2\arccos(x)$ is:

```math
|\Delta\gamma| \approx 2\left|\frac{d}{dx}\arccos(x)\right| |\Delta x| = \frac{2|\Delta x|}{\sqrt{1 - x^2}} = \frac{2|\Delta x|}{\sin(\gamma/2)} \approx \frac{4\epsilon_{\text{mach}}}{\gamma}
```

The smaller $\gamma$ gets, the *larger* the angle error blows up. And if someone tries to mask that instability by setting `np.isclose(cos_half, 1.0, atol=1e-7)` (as in `qnvkit/src/qnvkit/decompose/euler.py`), then $\gamma^2/8 \le 10^{-7}$ zeroes out every rotation below $\gamma \approx 8.9 \times 10^{-4}$ rad, producing a massive reconstruction error of $3.54 \times 10^{-4}$ on `Ry(5e-4)`.

**Why `2 * np.arctan2(|v10|, |v00|)` is immune to both disasters:**

- $|v_{10}| = \sin(\gamma/2) \approx \gamma/2$ does NOT add $1$ to a tiny quantity; floating-point stores $\gamma/2$ with all 53 bits of significand intact down to $\sim 10^{-308}$.
- Differentiate $g(y, x) = 2\mathrm{atan2}(y, x)$ at any point $(x, y) = (\cos\frac{\gamma}{2}, \sin\frac{\gamma}{2})$ on the unit circle:

```math
\nabla g = \left(\frac{\partial g}{\partial x}, \frac{\partial g}{\partial y}\right) = \left(\frac{-2y}{x^2 + y^2},\ \frac{2x}{x^2 + y^2}\right) = (-2\sin\frac{\gamma}{2},\ 2\cos\frac{\gamma}{2}) \implies \|\nabla g\|_2 = 2
```

The gradient norm is identically **$2$ everywhere** on $[0, \pi]$ (never blowing up at $0$ or $\pi$), keeping $|\Delta\gamma| \lesssim 2\epsilon_{\text{mach}} \approx 4.4 \times 10^{-16}$ across the entire range.

**Why do we still branch on `|v10| < 1e-12` and `|v00| < 1e-12`?**

Not for $\gamma$ (which `atan2` computes accurately even at $10^{-20}$), but for **$\arg(v_{10})$ and $\arg(v_{00})$**:

- If a matrix was computed by prior floating-point operations (such as KAK eigendecomposition in Sprint 2), a mathematically zero entry $v_{10} = 0$ often contains $10^{-16}$ rounding dust like `1.2e-16 - 0.9e-16j`.
- Calling `np.angle(v[1, 0])` on random rounding dust produces a **random garbage angle $\phi_{\text{dust}} \in (-\pi, \pi]$**, emitting two huge canceling rotations $R_z(+\phi_{\text{dust}})$ and $R_z(-\phi_{\text{dust}})$ instead of a clean single $R_z$ gate.
- Thresholding at `GIMBAL_TOL = 1e-12` eliminates all numerical dust cleanly while bounding the worst-case truncation error by:

```math
\max_{|v_{10}| < 10^{-12}} E_{\text{Frob}}\big(R_y(\gamma), I_2\big) = 2\sqrt{2}\sin\frac{\gamma}{4} \approx \frac{\gamma}{\sqrt{2}} \approx \sqrt{2}\,|v_{10}| < 1.42 \times 10^{-12} \ll 10^{-8}
```

For `Ry(1e-12)`, $|v_{10}| = 5 \times 10^{-13}$, giving $7.071 \times 10^{-13}$; for `Ry(pi - 1e-12)`, rounding at the threshold gives $7.072 \times 10^{-13}$, which is the `max_err=7.072e-13` printed by `verify.py`.

### 5.5 Haar Measure on $U(d)$ and Full Proof of Mezzadri's QR Algorithm (2007)

What does it mean mathematically to pick a unitary matrix $U \in U(d)$ "uniformly at random"?

#### Definition of Haar Measure
On the unit circle $U(1) = \lbrace e^{i\theta} : \theta \in [0, 2\pi)\rbrace$, "uniform" means the distribution of $e^{i\theta}$ does not change if you rotate the whole circle by any fixed phase $e^{i\phi_0}$.
By analogy, a probability distribution $\mu$ on $U(d)$ is the **Haar measure** if it is **left- and right-translation invariant**: for every fixed unitary matrix $W \in U(d)$ and any measurable subset $\mathcal{S} \subseteq U(d)$,

```math
\mathbb{P}(W U \in \mathcal{S}) = \mathbb{P}(U W \in \mathcal{S}) = \mathbb{P}(U \in \mathcal{S})
```

By Haar's Theorem (1933), every compact topological group (such as $U(d)$) possesses a **unique** probability measure with this invariance property.

#### Six-Step Proof That Mezzadri's Algorithm Samples the Exact Haar Measure
Let us prove from first principles why `haar.py` works:

**Step 1. Draw a Complex Ginibre Matrix $Z$:** Let $Z \in \mathbb{C}^{d\times d}$ have independent entries $Z_{jk} = \frac{1}{\sqrt{2}}(X_{jk} + i Y_{jk})$ with $X_{jk}, Y_{jk} \stackrel{\text{i.i.d.}}{\sim} \mathcal{N}(0, 1)$. The joint probability density of $Z$ is:

```math
p(Z) = \frac{1}{\pi^{d^2}} \prod_{j,k=1}^d e^{-|Z_{jk}|^2} = \frac{1}{\pi^{d^2}} \exp\!\left(-\sum_{j,k} |Z_{jk}|^2\right) = \frac{1}{\pi^{d^2}} \exp\!\big(-\mathrm{Tr}(Z^\dagger Z)\big)
```

**Step 2. Prove $Z$ is Left-Unitarily Invariant:** Let $W \in U(d)$ be any fixed unitary matrix and set $Z' = W Z$. Since $|\det W| = 1$ (unit Jacobian) and:

```math
\mathrm{Tr}((Z')^\dagger Z') = \mathrm{Tr}(Z^\dagger \underbrace{W^\dagger W}_{I_d} Z) = \mathrm{Tr}(Z^\dagger Z)
```

we have $p(W Z) = p(Z)$, so **$W Z$ has the exact same probability distribution as $Z$**. (Also note $\det(Z) \neq 0$ with probability $1$ because $\det(Z) = 0$ is a lower-dimensional polynomial surface of measure zero.)

**Step 3. Why Standard QR Is Ambiguous:** Any invertible $Z$ factors as $Z = Q R$ with $Q \in U(d)$ and $R$ upper-triangular. However, for any diagonal unitary matrix $\Lambda = \mathrm{diag}(e^{i\theta_1}, \dots, e^{i\theta_d})$, setting $\tilde{Q} = Q\Lambda$ and $\tilde{R} = \Lambda^\dagger R$ also satisfies $\tilde{Q}\tilde{R} = QR = Z$ with $\tilde{Q} \in U(d)$ and $\tilde{R}$ upper-triangular. Standard Householder QR (`np.linalg.qr`) picks $\Lambda$ depending on internal reflection pivot signs, breaking unitary invariance ($Q(WZ) \neq W Q(Z)$).

**Step 4. Make QR Unique by Enforcing Positive Real Diagonals on $\tilde{R}$:** Suppose $Z = Q_1 R_1 = Q_2 R_2$ are two QR factorizations of an invertible matrix $Z$ such that **both $R_1$ and $R_2$ have strictly real, positive diagonal entries** ($(R_1)_{jj} > 0$ and $(R_2)_{jj} > 0$). Rearranging gives:

```math
Q_2^\dagger Q_1 = R_2 R_1^{-1}
```

The left-hand side $Q_2^\dagger Q_1$ is **unitary**, while the right-hand side $R_2 R_1^{-1}$ is **upper-triangular**. The only upper-triangular unitary matrices are **diagonal** matrices (check column norms starting from column 1). Thus $Q_2^\dagger Q_1 = \mathrm{diag}((R_2)_{11}/(R_1)_{11}, \dots, (R_2)_{dd}/(R_1)_{dd})$. Since its diagonal entries have modulus $1$ (unitary) and are ratios of strictly positive real numbers, every diagonal entry must equal **$+1$**. Hence $Q_2^\dagger Q_1 = I_d \implies Q_1 = Q_2$ and $R_1 = R_2$.

**Step 5. Construct the Unique $\tilde{Q}(Z)$:** Starting from any LAPACK output $Z = Q R$, define $\Lambda = \mathrm{diag}(R_{11}/|R_{11}|, \dots, R_{dd}/|R_{dd}|)$, $\tilde{Q} = Q\Lambda$, and $\tilde{R} = \Lambda^\dagger R$. Notice $\tilde{R}_{jj} = (R_{jj}^* / |R_{jj}|) R_{jj} = |R_{jj}| > 0$, so $(\tilde{Q}(Z), \tilde{R}(Z))$ is **the unique positive-diagonal QR factorization of $Z$**.

**Step 6. Conclude Haar Invariance in One Line:** Multiply $Z$ on the left by any fixed unitary $W \in U(d)$:

```math
W Z = (W \tilde{Q}(Z))\,\tilde{R}(Z)
```

Look at the two factors on the right: $(W \tilde{Q}(Z))$ is unitary, and $\tilde{R}(Z)$ is upper-triangular with strictly positive real diagonal. By **uniqueness** (Step 4), the unique positive-diagonal Q-factor of $W Z$ must be $W \tilde{Q}(Z)$:

```math
\tilde{Q}(W Z) = W\,\tilde{Q}(Z)
```

Since $W Z \stackrel{d}{=} Z$ (Step 2), it follows immediately that $W\,\tilde{Q}(Z) \stackrel{d}{=} \tilde{Q}(Z)$ for every $W \in U(d)$. Therefore $\tilde{Q}(Z)$ is **strictly Haar-distributed on $U(d)$**.

#### Why $\mathbb{E}[U_{jk}] = 0$ and $\mathbb{E}[|\mathrm{Tr}(U)|^2] = 1$ (Checked in `test_sprint1.py`)

- Multiply $U$ by $W = -I_d \in U(d)$: by Haar invariance, $-U \stackrel{d}{=} U \implies \mathbb{E}[U_{jk}] = -\mathbb{E}[U_{jk}] \implies \mathbb{E}[U_{jk}] = 0$.
- Multiply $U$ on the left by diagonal phase matrix $W = \mathrm{diag}(e^{i\phi_1}, \dots, e^{i\phi_d})$: then $(W U)_{jj} = e^{i\phi_j} U_{jj}$, so for $j \neq k$, $\mathbb{E}[U_{jj} U_{kk}^*] = e^{i(\phi_j - \phi_k)}\mathbb{E}[U_{jj} U_{kk}^*]$ for all angles $\phi_j, \phi_k \implies \mathbb{E}[U_{jj} U_{kk}^*] = 0$. Meanwhile, multiplying by permutation matrices shows all $d^2$ entries have identical mean squared magnitude $\mathbb{E}[|U_{jk}|^2] = \frac{1}{d}$ (since each column has norm $\sum_{j=1}^d |U_{jk}|^2 = 1$). Summing over the diagonal:

```math
\mathbb{E}\!\left[|\mathrm{Tr}(U)|^2\right] = \sum_{j=1}^d \mathbb{E}[|U_{jj}|^2] + \sum_{j \neq k} \underbrace{\mathbb{E}[U_{jj} U_{kk}^*]}_{0} = d \cdot \frac{1}{d} = 1
```

Remarkably, $\mathbb{E}[|\mathrm{Tr}(U)|^2] = 1$ holds for **every dimension $d \ge 1$** ($d=2, d=4, \dots$). If someone omits Mezzadri's phase fix, $\mathbb{E}[|\mathrm{Tr}(Q)|^2]$ deviates noticeably above $1$, so our test catches biased QR samplers automatically.

### 5.6 Conceptual Preview of Sprint 2: Bell States and the Magic Basis $M$

Recall the four maximally entangled **Bell states** on two qubits:

```math
|\Phi^+\rangle = \frac{|00\rangle + |11\rangle}{\sqrt{2}}, \quad |\Phi^-\rangle = \frac{|00\rangle - |11\rangle}{\sqrt{2}}, \quad |\Psi^+\rangle = \frac{|01\rangle + |10\rangle}{\sqrt{2}}, \quad |\Psi^-\rangle = \frac{|01\rangle - |10\rangle}{\sqrt{2}}
```

Look closely at the 4 columns of `MAGIC_BASIS` in `src/unitary_synthesis/magic_basis.py`:

```math
M = \frac{1}{\sqrt{2}} \begin{pmatrix} 1 & 0 & 0 & i \\ 0 & i & 1 & 0 \\ 0 & i & -1 & 0 \\ 1 & 0 & 0 & -i \end{pmatrix} = \Big[\, |\Phi^+\rangle, \;\; i|\Psi^+\rangle, \;\; |\Psi^-\rangle, \;\; i|\Phi^-\rangle \,\Big]
```

Because the 4 Bell states form an orthonormal basis of $\mathbb{C}^4$ and multiplying columns by $i$ preserves unit norm and orthogonality, $M^\dagger M = I_4$ is unitary. What makes those specific factors of $i$ "magic"?
1. Every Bell state is a simultaneous eigenstate of $X \otimes X$, $Y \otimes Y$, and $Z \otimes Z$ with eigenvalues $\pm 1$! Hence $M^\dagger (X \otimes X) M$, $M^\dagger (Y \otimes Y) M$, and $M^\dagger (Z \otimes Z) M$ are **simultaneously real and diagonal**!
2. For any two local single-qubit special unitaries $A, B \in SU(2)$, conjugating $A \otimes B$ into the Magic Basis cancels all imaginary components identically, mapping $M^\dagger (A \otimes B) M \in SO(4)$ onto a **purely real $4 \times 4$ rotation matrix**!

In Edition 2 (Sprint 2), we will prove this isomorphism $SU(2) \otimes SU(2) / \lbrace\pm I\rbrace\cong SO(4)$ algebraically and use it to build the complete 2-qubit Cartan KAK synthesizer.

---

## Chapter 6: Complete Line-by-Line Walkthrough of All Sprint 1 Code

Every file below lives inside `s5-unitary-synthesis/`. Read this chapter alongside the source files so you can explain any line during the Stage 1 review Q&A.

### 6.1 `src/unitary_synthesis/gates.py`

```python
I2 = np.eye(2, dtype=np.complex128)
I4 = np.eye(4, dtype=np.complex128)
```
Creates the $2\times 2$ and $4\times 4$ identity matrices in 128-bit complex precision (`complex128`, two IEEE-754 64-bit floats per entry).

```python
X = np.array([[0.0, 1.0], [1.0, 0.0]], dtype=np.complex128)
Y = np.array([[0.0, -1.0j], [1.0j, 0.0]], dtype=np.complex128)
Z = np.array([[1.0, 0.0], [0.0, -1.0]], dtype=np.complex128)
H = (1.0 / np.sqrt(2.0)) * np.array([[1.0, 1.0], [1.0, -1.0]], dtype=np.complex128)
S = np.array([[1.0, 0.0], [0.0, 1.0j]], dtype=np.complex128)
T = np.array([[1.0, 0.0], [0.0, np.exp(0.25j * np.pi)]], dtype=np.complex128)
```
Defines the six fixed single-qubit benchmark gates from Chapter 3 (`0.25j * np.pi` is $i\pi/4$).

```python
CNOT = np.array(
    [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, 1.0, 0.0],
    ],
    dtype=np.complex128,
)
```
Big-endian $\text{CNOT}_{0\to 1}$ in basis $\lbrace|00\rangle, |01\rangle, |10\rangle, |11\rangle\rbrace$: leaves indices `0` (`|00>`) and `1` (`|01>`) unchanged, and swaps indices `2` (`|10>`) and `3` (`|11>`). `CNOT_10` instead swaps indices `1` (`|01>`) and `3` (`|11>`). `CZ` negates index `3` (`|11>`). `SWAP` swaps indices `1` and `2`, and `ISWAP` swaps indices `1` and `2` multiplied by `1.0j`.

```python
def rx(theta: float) -> np.ndarray:
    half = 0.5 * float(theta)
    c, s = np.cos(half), np.sin(half)
    return np.array([[c, -1.0j * s], [-1.0j * s, c]], dtype=np.complex128)

def ry(theta: float) -> np.ndarray:
    half = 0.5 * float(theta)
    c, s = np.cos(half), np.sin(half)
    return np.array([[c, -s], [s, c]], dtype=np.complex128)

def rz(theta: float) -> np.ndarray:
    half = 0.5 * float(theta)
    return np.array([[np.exp(-1.0j * half), 0.0], [0.0, np.exp(1.0j * half)]], dtype=np.complex128)
```
Implements $R_x(\theta), R_y(\theta), R_z(\theta)$ from Chapter 3.1. Casting `float(theta)` ensures clean scalar arithmetic even if `theta` arrives as a 0D NumPy scalar.

---

### 6.2 `src/unitary_synthesis/validation.py`

```python
UNITARY_ATOL = 1e-10

def validate_unitary(matrix: object, *, atol: float = UNITARY_ATOL) -> np.ndarray:
    if atol < 0.0:
        raise ValueError(f"Unitarity tolerance must be non-negative, got {atol}.")
```
Keyword-only `atol` defaults to $10^{-10}$ and rejects negative tolerances immediately.

```python
    arr = np.asarray(matrix)
    if arr.dtype.kind not in ("i", "u", "f", "c"):
        raise ValueError(f"Expected a numeric matrix, got dtype '{arr.dtype}'.")
    if arr.ndim != 2:
        raise ValueError(f"Expected a 2D matrix, got {arr.ndim}D array with shape {arr.shape}.")
```
- `np.asarray` converts Python lists, tuples, or arrays into an `ndarray` view.
- `arr.dtype.kind` checks NumPy's single-character type category: `i` (signed integer), `u` (unsigned integer), `f` (float), `c` (complex). Strings (`U`, `S`), objects (`O` such as `None`), and booleans (`b`) are rejected with `ValueError`.
- `arr.ndim != 2` rejects scalars, 1D vectors, and 3D+ tensors.

```python
    rows, cols = arr.shape
    if rows != cols:
        raise ValueError(f"Expected a square matrix, got shape {rows}x{cols}.")
    if rows not in (2, 4):
        if rows >= 8 and (rows & (rows - 1)) == 0:
            raise ValueError(
                f"Unsupported unitary size {rows}x{cols}: Stage 1 supports 2x2 and 4x4; n-qubit synthesis is Stage 2."
            )
        raise ValueError(f"Invalid matrix size {rows}x{cols}: expected 2x2 or 4x4.")
```
- Rejects non-square matrices.
- For square matrices outside $\lbrace2, 4\rbrace$, uses the binary power-of-two test `(rows & (rows - 1)) == 0` (in binary, $2^n$ is `100...0` and $2^n - 1$ is `011...1`, so their bitwise AND is zero) to give a specific error message when someone passes an 8x8 (3-qubit) or 16x16 (4-qubit) Stage 2 matrix versus an impossible dimension like 3x3 or 6x6.

```python
    u = np.array(arr, dtype=np.complex128, copy=True)
    if not np.all(np.isfinite(u)):
        raise ValueError("Matrix contains NaN or Inf entries.")

    identity = np.eye(rows, dtype=np.complex128)
    unitarity_err = float(np.linalg.norm(u.conj().T @ u - identity, ord="fro"))
    if unitarity_err > atol:
        raise ValueError(f"Matrix is not unitary: ||U^H U - I||_F = {unitarity_err:.3e} > {atol:.3e}.")

    return u
```
- Allocates a fresh `complex128` copy (`copy=True`) so callers cannot accidentally alias internal buffers.
- Checks finiteness (`!isnan` and `!isinf` on both real and imaginary parts) *before* calling `linalg.norm`, preventing cryptic BLAS NaN propagation.
- Computes $\Vert U^\dagger U - I\Vert_F$ and rejects if larger than `atol`. Deliberately accepts any determinant $|\det U| = 1$ (not just $\det U = +1$).

---

### 6.3 `src/unitary_synthesis/metrics.py`

```python
RECON_PASS_TOL = 1e-8

def optimal_global_phase(target: np.ndarray, reconstructed: np.ndarray) -> float:
    overlap = complex(np.trace(reconstructed.conj().T @ target))
    if abs(overlap) == 0.0:
        return 0.0
    return float(np.angle(overlap))
```
Implements $\phi^* = \arg(\mathrm{Tr}(\tilde{U}^\dagger U))$ from Chapter 4.2. If `overlap == 0` (orthogonal matrices such as `I2` vs `X`), returns `0.0` cleanly.

```python
def phase_aligned_frobenius_error(target: np.ndarray, reconstructed: np.ndarray) -> float:
    t = np.asarray(target, dtype=np.complex128)
    r = np.asarray(reconstructed, dtype=np.complex128)
    if t.shape != r.shape:
        raise ValueError(f"Shape mismatch: target {t.shape} != reconstructed {r.shape}.")
    phi = optimal_global_phase(t, r)
    return float(np.linalg.norm(t - np.exp(1j * phi) * r, ord="fro"))
```
Validates equal shapes, rotates `r` by the optimal scalar phase `exp(1j * phi)`, and returns the Frobenius distance $\Vert U - e^{i\phi^*}\tilde{U}\Vert_F$.

---

### 6.4 `src/unitary_synthesis/circuit.py`

```python
@dataclass(frozen=True)
class GateOp:
    name: str
    qubits: tuple[int, ...]
    params: tuple[float, ...] = ()
```
Immutable gate record. Example: `GateOp("RY", (0,), (1.570796,))` or `GateOp("CNOT", (0, 1))`.

```python
def _op_unitary(op: GateOp, num_qubits: int) -> np.ndarray:
    name = op.name.upper()
    if any(q < 0 or q >= num_qubits for q in op.qubits):
        raise ValueError(f"Gate {op} references qubit outside [0, {num_qubits - 1}].")
```
Checks qubit bounds first. Then:
- **1-qubit op (`len(op.qubits) == 1`):** Looks up fixed matrix (`I, X, Y, Z, H, S, T`) or single-angle rotation (`RX, RY, RZ`, asserting `len(op.params) == 1`). On a 1-qubit circuit, returns the $2\times 2$ matrix `g`. On a 2-qubit circuit, embeds `g` into $4\times 4$ big-endian space via `np.kron(g, gates.I2)` when `op.qubits[0] == 0` or `np.kron(gates.I2, g)` when `op.qubits[0] == 1`.
- **2-qubit op (`len(op.qubits) == 2`):** Requires `num_qubits == 2` and `op.qubits[0] != op.qubits[1]`. Maps `("CNOT", "CX")` to `gates.CNOT` when `qubits == (0, 1)` and `gates.CNOT_10` when `qubits == (1, 0)`; maps `CZ`, `SWAP`, `ISWAP` to their $4\times 4$ matrices.

```python
@dataclass
class Circuit:
    num_qubits: int
    global_phase: float = 0.0
    ops: list[GateOp] = field(default_factory=list)

    def cnot_count(self) -> int:
        return sum(1 for op in self.ops if op.name.upper() in {"CNOT", "CX"})

    def to_unitary(self) -> np.ndarray:
        if self.num_qubits not in (1, 2):
            raise ValueError(f"Stage 1 simulator supports 1 or 2 qubits, got {self.num_qubits}.")
        dim = 1 << self.num_qubits
        u = np.exp(1j * float(self.global_phase)) * np.eye(dim, dtype=np.complex128)
        for op in self.ops:
            u = _op_unitary(op, self.num_qubits) @ u
        return u
```
Look closely at `u = _op_unitary(op, self.num_qubits) @ u`: because `ops[0]` acts first on $|\psi\rangle$, `ops[1]` multiplies on the **left** of `ops[0]`, matching Chapter 3.4's time-order vs matrix-order rule.

---

### 6.5 `src/unitary_synthesis/haar.py`

```python
def haar_random_unitary(dim: int, rng: np.random.Generator) -> np.ndarray:
    if dim < 1:
        raise ValueError(f"Dimension must be >= 1, got {dim}.")
    z = (rng.standard_normal((dim, dim)) + 1j * rng.standard_normal((dim, dim))) / np.sqrt(2.0)
    q, r = np.linalg.qr(z)
    diag = np.diag(r)
    abs_diag = np.abs(diag)
    phases = np.where(abs_diag > 0.0, diag / np.where(abs_diag > 0.0, abs_diag, 1.0), 1.0)
    return q * phases[np.newaxis, :]
```
Implements Steps 1 to 5 of Mezzadri's theorem (Section 5.5). Notice the nested `np.where(abs_diag > 0.0, abs_diag, 1.0)` inside the denominator: in NumPy, `np.where(cond, a / b, 1.0)` evaluates `a / b` across the whole array *before* selecting elements, so replacing zeros in the denominator beforehand prevents floating-point `RuntimeWarning: invalid value encountered in divide`. Finally `q * phases[np.newaxis, :]` scales each column `j` of `q` by `phases[j]` in $O(d^2)$ time without building a dense $d\times d$ diagonal matrix.

`generate_haar_batch(dim, count, seed)` validates `count >= 0`, creates an isolated `np.random.default_rng(seed)` stream, handles `count == 0` with shape `(0, dim, dim)`, and stacks `count` Haar samples deterministically.

---

### 6.6 `src/unitary_synthesis/zyz.py`

```python
def _wrap_pi_with_phase(angle: float) -> tuple[float, float]:
    k = int(np.floor((angle + np.pi) / (2.0 * np.pi)))
    wrapped = float(angle - 2.0 * np.pi * k)
    if wrapped <= -np.pi:
        wrapped += 2.0 * np.pi
        k -= 1
    return wrapped, (float(np.pi) if (k % 2) != 0 else 0.0)
```
Wraps any real angle into $(-\pi, \pi]$ via $\theta_{\text{wrap}} = \theta - 2\pi k$. By Section 3.2, $R_z(\theta) = R_z(\theta_{\text{wrap}} + 2\pi k) = (-1)^k R_z(\theta_{\text{wrap}}) = e^{i\pi (k \bmod 2)} R_z(\theta_{\text{wrap}})$, so whenever `k % 2 != 0`, it returns `pi` to shift `alpha`.

```python
def decompose_zyz(u2: np.ndarray, *, tol: float = GIMBAL_TOL) -> tuple[float, float, float, float]:
    u = validate_unitary(u2)
    if u.shape != (2, 2):
        raise ValueError(f"decompose_zyz requires a 2x2 unitary, got {u.shape}.")

    det = complex(np.linalg.det(u))
    alpha = 0.5 * float(np.angle(det))
    v = np.exp(-1j * alpha) * u

    abs_v00 = float(abs(v[0, 0]))
    abs_v10 = float(abs(v[1, 0]))
    gamma = 2.0 * float(np.arctan2(abs_v10, abs_v00))
```
Projects $U \to V = e^{-i\alpha} U \in SU(2)$ and extracts $\gamma \in [0, \pi]$ via `arctan2` (Section 5.4).

```python
    if abs_v10 < tol:
        gamma = 0.0
        beta = -2.0 * float(np.angle(v[0, 0]))
        delta = 0.0
    elif abs_v00 < tol:
        gamma = float(np.pi)
        beta = 2.0 * float(np.angle(v[1, 0]))
        delta = 0.0
    else:
        half_sum = -float(np.angle(v[0, 0]))
        half_diff = float(np.angle(v[1, 0]))
        beta = half_sum + half_diff
        delta = half_sum - half_diff

    beta, shift_b = _wrap_pi_with_phase(beta)
    delta, shift_d = _wrap_pi_with_phase(delta)
    alpha, _ = _wrap_pi_with_phase(alpha + shift_b + shift_d)
    return alpha, beta, gamma, delta
```
Handles the $\gamma = 0$ gimbal lock, $\gamma = \pi$ gimbal lock, and general branches, then wraps `beta`, `delta`, and `alpha` consistently so `exp(1j*alpha) * Rz(beta) @ Ry(gamma) @ Rz(delta)` equals `u2` to machine precision (even including global phase!).

```python
def synthesize_single_qubit(u2, *, tol=GIMBAL_TOL, prune_tol=GIMBAL_TOL) -> Circuit:
    alpha, beta, gamma, delta = decompose_zyz(u2, tol=tol)
    ops: list[GateOp] = []
    if abs(delta) >= prune_tol:
        ops.append(GateOp("RZ", (0,), (delta,)))
    if abs(gamma) >= prune_tol:
        ops.append(GateOp("RY", (0,), (gamma,)))
    if abs(beta) >= prune_tol:
        ops.append(GateOp("RZ", (0,), (beta,)))
    return Circuit(num_qubits=1, global_phase=alpha, ops=ops)
```
Appends `RZ(delta)`, `RY(gamma)`, `RZ(beta)` in left-to-right circuit time order while skipping rotations smaller than `1e-12`.

---

### 6.7 `magic_basis.py`, Sprint 2-3 Stubs, `verify.py`, `synthesize.py`, and `tests/`

- `src/unitary_synthesis/magic_basis.py`: Defines `MAGIC_BASIS` ($M$), `MAGIC_XX_DIAG`, `MAGIC_YY_DIAG`, `MAGIC_ZZ_DIAG`, `to_magic_basis(u4)`, `from_magic_basis(u_magic)`, and the Sprint 2 stub `project_to_su4`.
- `src/unitary_synthesis/kronecker.py`, `weyl.py`, `kak.py`: Clean interfaces raising `NotImplementedError` for Sprints 2 and 3.
- `verify.py`: Inserts `ROOT / "src"` into `sys.path`, verifies setup (`--check-setup`), executes all 8 named Stage 1 verification checks (printing `[PASS]` with measured max errors on the 4 Sprint 1 checks and `[PENDING]` on the 4 Sprint 2-3 checks), and returns exit code `0` only when `8/8` checks pass.
- `synthesize.py`: CLI tool supporting `--gate <NAME>` and `--file <PATH.npy/.json>`, printing qubit count, gate list, CNOT count, and phase-aligned Frobenius error.
- `tests/`: 64 unit, property, statistical, edge-case, and subprocess CLI tests (`test_conventions.py`, `test_sprint1.py`, `test_cli_and_verify.py`).

---

## Chapter 7: Worked Practice Exercises and Review-Day Oral Defense Q&A

### 7.1 Worked Practice Exercises (Try Before Reading Solutions!)

#### Exercise 1: Parameter Counting
How many CNOT gates are needed in the worst case for a general 3-qubit unitary $U \in SU(8)$ by parameter counting alone?

*Solution:*
- $\dim_{\mathbb{R}} SU(8) = 8^2 - 1 = 63$ real parameters.
- Before any CNOTs, 3 single-qubit gates $A \otimes B \otimes C$ give $3 \times 3 = 9$ parameters.
- As proved in Section 1.3, each CNOT followed by two single-qubit gates on its control and target wires adds at most $6 - 2 = 4$ new parameters.
- Therefore $9 + 4k \ge 63 \implies 4k \ge 54 \implies k \ge \lceil 54 / 4 \rceil = \mathbf{14\text{ CNOTs}}$ is a hard mathematical lower bound for generic 3-qubit gates! (In literature, the best known universal 3-qubit circuits use 20 CNOTs analytically via Quantum Shannon Decomposition, or 14 to 15 numerically.)

#### Exercise 2: ZYZ Decomposition by Hand
Find $(\alpha, \beta, \gamma, \delta)$ for the gate $U = R_x(\theta)$ assuming $\theta \in (0, \pi)$:

```math
U = R_x(\theta) = \begin{pmatrix} \cos\frac{\theta}{2} & -i\sin\frac{\theta}{2} \\ -i\sin\frac{\theta}{2} & \cos\frac{\theta}{2} \end{pmatrix}
```

*Solution:*
1. $\det(R_x(\theta)) = \cos^2\frac{\theta}{2} - (-i\sin\frac{\theta}{2})^2 = \cos^2\frac{\theta}{2} + \sin^2\frac{\theta}{2} = +1 \implies \alpha = 0$ and $V = U$.
2. $|v_{00}| = \cos(\theta/2)$ and $|v_{10}| = \sin(\theta/2) \implies \gamma = 2\mathrm{atan2}(\sin\frac{\theta}{2}, \cos\frac{\theta}{2}) = \theta$.
3. $\arg(v_{00}) = 0$ and $\arg(v_{10}) = \arg(-i\sin\frac{\theta}{2}) = -\frac{\pi}{2}$.
4. $\beta = -0 + (-\pi/2) = -\frac{\pi}{2}$ and $\delta = -0 - (-\pi/2) = +\frac{\pi}{2}$.
5. Conclusion: $R_x(\theta) = R_z(-\pi/2)\,R_y(\theta)\,R_z(\pi/2)$! (Geometrically: rotate $x$-axis onto $y$-axis by $+\pi/2$ around $z$, rotate around $y$ by $\theta$, rotate back by $-\pi/2$ around $z$.)

#### Exercise 3: Entanglement Determinant Check
Which of these two 2-qubit states is entangled, and why?

```math
|\psi_A\rangle = \frac{1}{2}(|00\rangle - |01\rangle - |10\rangle + |11\rangle), \qquad |\psi_B\rangle = \frac{1}{2}(|00\rangle + |01\rangle + |10\rangle - |11\rangle)
```

*Solution:*
- For $|\psi_A\rangle$: $\psi_{00}\psi_{11} - \psi_{01}\psi_{10} = \left(\frac{1}{2}\right)\left(\frac{1}{2}\right) - \left(-\frac{1}{2}\right)\left(-\frac{1}{2}\right) = \frac{1}{4} - \frac{1}{4} = 0$. Product state! Indeed $|\psi_A\rangle = |-\rangle \otimes |-\rangle$.
- For $|\psi_B\rangle$: $\psi_{00}\psi_{11} - \psi_{01}\psi_{10} = \left(\frac{1}{2}\right)\left(-\frac{1}{2}\right) - \left(\frac{1}{2}\right)\left(\frac{1}{2}\right) = -\frac{1}{2} \neq 0$. Maximally entangled! (In fact, $|\psi_B\rangle = \text{CZ}(|+\rangle \otimes |+\rangle)$!)

### 7.2 Stage 1 Review-Day Oral Defense Q&A Bank (20% Understanding Grade)

1. **Q: Why do we reject non-unitary matrices, yet we do NOT check `det(U) == 1`?**
   A: Quantum evolution must preserve probability norms ($\Vert U|\psi\rangle\Vert= 1$), which is equivalent to $U^\dagger U = I$. A valid unitary has $|\det U| = 1$, not necessarily $\det U = +1$; standard gates like $H, X, Y, Z, \text{CNOT}, \text{SWAP}$ all have $\det = -1$, and $T$ has $\det = e^{i\pi/4}$. We validate $U^\dagger U = I$ and then factor out the global phase $\det(U)^{1/d}$ into $SU(d)$.
2. **Q: How does your error metric remove global phase, and why doesn't it break when $\mathrm{Tr}(U) = 0$?**
   A: Minimizing $\Vert U - e^{i\phi}\tilde{U}\Vert_F^2$ analytically gives $e^{i\phi^*} = \mathrm{Tr}(\tilde{U}^\dagger U) / |\mathrm{Tr}(\tilde{U}^\dagger U)|$. Even if $\mathrm{Tr}(U) = 0$ (like Pauli $X$ or CNOT), $\tilde{U}^\dagger U \approx e^{i\phi} I_d$, whose trace has magnitude $d \in \lbrace2, 4\rbrace\neq 0$.
3. **Q: Why does your Frobenius check `< 1e-8` guarantee accurate quantum measurements?**
   A: Because $\Vert A\Vert_2 \le \Vert A\Vert_F$, a Frobenius error below $10^{-8}$ implies operator-norm error $E(U, e^{i\phi^*}\tilde{U}) < 10^{-8}$, which bounds the worst-case difference in any measurement outcome probability by $2 \times 10^{-8}$.
4. **Q: Why use `2 * atan2(|v10|, |v00|)` instead of `2 * arccos(|v00|)` in ZYZ?**
   A: Near $\gamma = 0$, $|v_{00}| = \cos(\gamma/2) \approx 1 - \gamma^2/8$ loses half its mantissa digits and $\frac{d}{dx}\arccos(x) = -1/\sqrt{1 - x^2}$ blows up to infinity, collapsing float64 accuracy from $10^{-16}$ to $\sim 10^{-8}$. `atan2(|v10|, |v00|)` uses $\sin(\gamma/2) \approx \gamma/2$ directly and has constant gradient norm $2$ across $[0, \pi]$.
5. **Q: What happens physically and mathematically during ZYZ gimbal lock?**
   A: When $\gamma = 0$, $R_y(0) = I$ so both $Z$-rotations act around the exact same axis ($R_z(\beta)R_z(\delta) = R_z(\beta + \delta)$), leaving only $\beta + \delta$ observable. When $\gamma = \pi$, $R_y(\pi)$ flips $\hat{z} \to -\hat{z}$, leaving only $\beta - \delta$ observable. Furthermore, $10^{-16}$ numerical noise in a zero entry would give random phase garbage from `np.angle`, so we threshold $|v_{10}| < 10^{-12}$ and $|v_{00}| < 10^{-12}$ and set $\delta = 0$.
6. **Q: Why does `_wrap_pi_with_phase` add $\pi$ to global phase $\alpha$ when wrapping an angle by $2\pi$?**
   A: Single-qubit rotations live in $SU(2)$ and use half-angles $\theta/2$, which double-covers 3D Bloch rotations $SO(3)$. Shifting $\theta \to \theta + 2\pi$ multiplies $R_z(\theta)$ by $\cos\pi = -1 = e^{i\pi}$.
7. **Q: Why can't you sample random unitaries with plain `Q, R = np.linalg.qr(Z)`?**
   A: QR factorization is non-unique up to diagonal unit phases $Q\Lambda, \Lambda^\dagger R$, and LAPACK's pivot choices break left-unitary invariance. Multiplying column $j$ of $Q$ by $R_{jj}/|R_{jj}|$ (Mezzadri 2007) forces $\tilde{R}$ to have strictly positive real diagonal entries, making the factorization unique and therefore strictly Haar-invariant.

---

# Edition 2 (Sprint 2: 29 Dec 2026 to 11 Jan 2027) - Placeholder

Upcoming sections to be written alongside Sprint 2 code:
- Complete proof of the Magic Basis isomorphism $M^\dagger (SU(2) \otimes SU(2)) M = SO(4)$
- Fourth-root determinant branch tracking for $U(4) \to SU(4)$
- Van Loan-Pitsianis rank-1 SVD Kronecker factorization (`kronecker.py`)
- Cartan KAK Lie-algebraic derivation and Vatan-Williams 3-CNOT circuit construction
- Line-by-line walkthrough of all Sprint 2 modules

# Edition 3 (Sprint 3: 12 Jan 2027 to 25 Jan 2027) - Placeholder

Upcoming sections to be written alongside Sprint 3 code:
- Simultaneous real-symmetric block-`eigh` diagonalization for repeated eigenvalues in $P = U_M^T U_M$
- Weyl chamber tetrahedral geometry, Makhlin local invariants $(G_1, G_2)$, and optimal 0/1/2/3-CNOT dispatch
- Line-by-line walkthrough of `weyl.py`, `kak.py`, and report table/plot generation in `verify.py`

# Edition 4 (Sprint 4: 26 Jan 2027 to 08 Feb 2027) - Placeholder

Upcoming sections to be written before Stage 1 submission:
- Bridge to Stage 2: Quantum Shannon Decomposition (Cosine-Sine Decomposition) vs numerical gradient optimization
- Complete 20-minute Stage 1 review presentation and live-demo dry-run guide
