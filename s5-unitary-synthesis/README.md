# Problem S5: Analytic Unitary Synthesis (Stage 1)

Team: Cat in the Box
Program: PES University (QuaNaD Lab) and C-DAC Quantum Hackathon 2026 Follow-on Project (QC-C2-02)

## Project Summary

This package implements the Stage 1 analytic unitary synthesis engine in pure Python using NumPy and SciPy. Given a 2x2 (single-qubit) or 4x4 (two-qubit) unitary matrix, it validates the input, decomposes it into elementary single-qubit rotations and CNOT gates, and verifies reconstruction accuracy up to global phase.

Stage 1 scope and current status:

1. Input validation (implemented): rejects non-numeric, non-2D, non-square, non-finite, wrong-sized, and non-unitary matrices while accepting unitaries with arbitrary global phase (`det(U) != 1`).
2. Single-qubit ZYZ decomposition (implemented): decomposes any U in U(2) into `U = exp(i * alpha) * Rz(beta) * Ry(gamma) * Rz(delta)` using `gamma = 2 * atan2(|v10|, |v00|)` with explicit gimbal-lock handling at `gamma = 0` and `gamma = pi`.
3. Two-qubit Cartan KAK decomposition (scheduled for Sprints 2 and 3): decomposes any U in U(4) via the Magic Basis using at most 3 CNOT gates, with optimal 0, 1, 2, or 3 CNOT specialization across the Weyl chamber and repeated-eigenvalue diagonalization.

Stage 2 (n-qubit decomposition and gradient-based numerical synthesis) is out of scope for Stage 1 and is not included here.

## Prerequisites

- Python 3.11 or newer (tested on Python 3.12.13)
- `pip` and the standard library `venv` module
- Git (to clone the repository)
- No quantum hardware access, cloud accounts, or external quantum SDKs are required. All matrix simulation and verification run locally on CPU using NumPy and SciPy.

Check your Python version before starting:

```bash
# Linux / macOS
python3 --version

# Windows (PowerShell or Command Prompt)
py -3 --version
```

## Setup Instructions (Universal Across Operating Systems)

All commands below assume you start from the root of the cloned repository and move into `s5-unitary-synthesis/`.

### 1. Clone and enter the project directory

```bash
git clone https://github.com/kthiru-44/CDAC-Hack.git
cd CDAC-Hack/s5-unitary-synthesis
```

### 2. Create and activate a virtual environment

Linux and macOS (bash / zsh):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Linux and macOS (fish shell):

```fish
python3 -m venv .venv
source .venv/bin/activate.fish
```

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, allow local scripts for the current session only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

Windows (Command Prompt):

```cmd
py -3 -m venv .venv
.venv\Scripts\activate.bat
```

### 3. Install pinned dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Pinned packages installed from `requirements.txt`:

- `numpy==2.5.5`
- `scipy==1.18.1`
- `matplotlib==3.11.2`
- `pytest==9.2.0`

## Running Verification and Tests

You do not need to set `PYTHONPATH` or run an editable install (`pip install -e .`). Both `verify.py` and `synthesize.py` add `src/` to `sys.path` automatically, and `pyproject.toml` configures `pythonpath = ["src"]` for `pytest`.

### Reproduce all Stage 1 checks (single command)

```bash
python verify.py
```

`verify.py` runs each Stage 1 check, prints `[PASS]`, `[PENDING]`, or `[FAIL]` with measured maximum errors, and exits with status `0` once all 8 checks pass (and `1` while any check is pending or failing).

To check only the environment dependencies and algebraic conventions:

```bash
python verify.py --check-setup
```

### Run the full unit test suite

```bash
pytest -q
```

### Synthesize a single matrix from the command line

Named benchmark gate:

```bash
python synthesize.py --gate H
python synthesize.py --gate T
```

Custom matrix stored as a `.npy` file or `.json` file (either a 2D list of real numbers or `{"real": [[...]], "imag": [[...]]}`):

```bash
python synthesize.py --file path/to/unitary.npy
python synthesize.py --file path/to/unitary.json
```

## Troubleshooting

- `python: command not found` on Linux/macOS: make sure the virtual environment is activated, or invoke `.venv/bin/python` directly.
- `No module named venv` on Debian/Ubuntu: install the system venv package with `sudo apt install python3-venv`.
- Matplotlib GUI backend issues on headless Linux servers: `verify.py` uses a non-interactive backend (`Agg`) when generating plots, so no display server is required.

## Repository Layout

```text
s5-unitary-synthesis/
|-- README.md                       Setup, usage, and verification instructions
|-- requirements.txt                Exact pinned package versions
|-- pyproject.toml                  Package metadata and pytest configuration
|-- verify.py                       Master Stage 1 verification script
|-- synthesize.py                   Command-line tool for live synthesis demos
|-- docs/
|   |-- CONVENTIONS.md              Gate definitions, qubit ordering, Magic Basis, tolerances
|   `-- S5_Study_Textbook.md        In-depth theory textbook and line-by-line code walkthrough
|-- src/unitary_synthesis/
|   |-- __init__.py                 Package version
|   |-- gates.py                    Canonical 1-qubit and 2-qubit gate matrices
|   |-- validation.py               Input shape, finiteness, and unitarity validation
|   |-- metrics.py                  Global-phase-aligned Frobenius error metric
|   |-- circuit.py                  Circuit IR and exact dense unitary simulator
|   |-- haar.py                     Deterministic Mezzadri Haar-random unitary generator
|   |-- zyz.py                      Single-qubit ZYZ decomposition and synthesis
|   |-- magic_basis.py              Magic Basis M and SU(4) transform utilities
|   |-- kronecker.py                Rank-1 SVD Kronecker factorization (Sprint 2)
|   |-- weyl.py                     Weyl chamber CNOT classification (Sprint 3)
|   `-- kak.py                      Two-qubit Cartan KAK synthesis (Sprints 2 and 3)
|-- data/test_cases/
|   `-- haar_1q_1000.npz            Fixed 1,000 Haar-random U(2) test matrices (seed 20261228)
|-- tests/
|   |-- test_conventions.py         Algebraic convention checks
|   |-- test_sprint1.py             Validation, metrics, circuit, Haar, and ZYZ tests
|   `-- test_cli_and_verify.py      End-to-end CLI and verify.py tests
`-- results/                        Generated tables and plots from verify.py
```
