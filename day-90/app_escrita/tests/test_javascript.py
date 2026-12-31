"""Roda os testes das regras em JavaScript (tests/js) quando o Node.js está instalado."""

import shutil
import subprocess

import pytest

from app import config

NODE = shutil.which("node")


@pytest.mark.skipif(NODE is None, reason="Node.js não instalado: os testes do motor em JavaScript são opcionais.")
def test_motor_teclas_e_cores_em_javascript():
    resultado = subprocess.run(
        [NODE, "--test", "tests/js/motor.test.mjs"],
        cwd=config.BASE_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
