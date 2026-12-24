"""Subprocess tests for synthesize.py and verify.py without setting PYTHONPATH."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys

import numpy as np

from unitary_synthesis import gates

ROOT = Path(__file__).resolve().parents[1]


def _clean_env() -> dict[str, str]:
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    return env


def _parse_error(stdout: str) -> float:
    match = re.search(r"Phase-aligned Frobenius error:\s*([0-9.eE+-]+)", stdout)
    assert match is not None, f"Could not find error line in output:\n{stdout}"
    return float(match.group(1))


def test_cli_named_gates() -> None:
    for gate in ("H", "I2", "X", "T"):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "synthesize.py"), "--gate", gate],
            cwd=ROOT,
            env=_clean_env(),
            capture_output=True,
            text=True,
            check=True,
        )
        assert _parse_error(proc.stdout) < 1e-12


def test_cli_file_inputs_npy_and_json(tmp_path: Path) -> None:
    # .npy complex unitary.
    npy_path = tmp_path / "u_ry.npy"
    np.save(npy_path, gates.ry(0.73))
    proc_npy = subprocess.run(
        [sys.executable, str(ROOT / "synthesize.py"), "--file", str(npy_path)],
        cwd=ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=True,
    )
    assert _parse_error(proc_npy.stdout) < 1e-12

    # JSON {real, imag} format.
    u_complex = gates.rz(0.4) @ gates.ry(1.1) @ gates.rz(-0.3)
    json_complex_path = tmp_path / "u_complex.json"
    json_complex_path.write_text(
        json.dumps({"real": u_complex.real.tolist(), "imag": u_complex.imag.tolist()}),
        encoding="utf-8",
    )
    proc_jc = subprocess.run(
        [sys.executable, str(ROOT / "synthesize.py"), "--file", str(json_complex_path)],
        cwd=ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=True,
    )
    assert _parse_error(proc_jc.stdout) < 1e-12

    # JSON 2D real list format (Hadamard).
    json_real_path = tmp_path / "u_real.json"
    json_real_path.write_text(json.dumps(gates.H.real.tolist()), encoding="utf-8")
    proc_jr = subprocess.run(
        [sys.executable, str(ROOT / "synthesize.py"), "--file", str(json_real_path)],
        cwd=ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=True,
    )
    assert _parse_error(proc_jr.stdout) < 1e-12

    # Non-unitary matrix must fail with non-zero exit code.
    bad_path = tmp_path / "bad.npy"
    np.save(bad_path, 2.0 * gates.I2)
    proc_bad = subprocess.run(
        [sys.executable, str(ROOT / "synthesize.py"), "--file", str(bad_path)],
        cwd=ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
    )
    assert proc_bad.returncode != 0


def test_verify_script_setup_and_stage1_status() -> None:
    setup = subprocess.run(
        [sys.executable, str(ROOT / "verify.py"), "--check-setup"],
        cwd=ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
        check=True,
    )
    assert "SETUP PASS" in setup.stdout

    full = subprocess.run(
        [sys.executable, str(ROOT / "verify.py")],
        cwd=ROOT,
        env=_clean_env(),
        capture_output=True,
        text=True,
    )
    assert "[FAIL]" not in full.stdout
    for name in (
        "INPUT_VALIDATION_WRONG_SIZE",
        "INPUT_VALIDATION_NON_UNITARY",
        "ZYZ_NAMED_AND_DEGENERATE",
        "ZYZ_HAAR_1000",
    ):
        assert f"[PASS]    {name}" in full.stdout
    assert "Summary: 4/8 Stage 1 checks passing." in full.stdout
