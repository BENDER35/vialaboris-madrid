import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "vialaboris.py"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=60)


def test_info():
    r = run("info")
    assert r.returncode == 0
    assert "Vialaboris Madrid" in r.stdout
    assert "cert" in r.stdout


def test_certificados_json():
    r = run("certificados", "--json")
    assert r.returncode == 0
    data = json.loads(r.stdout)
    assert isinstance(data, list)
    # each item should have expected keys
    if data:
        assert "name" in data[0]
        assert "source" in data[0]


def test_listar_no_crash():
    r = run("listar", "--filtro", "ingles")
    # may return 0 even if no courses extracted; must not crash
    assert r.returncode == 0
    assert ("Se encontraron" in r.stdout) or ("No se pudieron extraer" in r.stdout) or ("vialaboris" in r.stdout.lower())


def test_help():
    r = run("--help")
    assert r.returncode == 0
    assert "solicitar" in r.stdout


def test_solicitar_pin_http_message():
    r = run("solicitar", "--metodo", "pin", "--modo", "http", "--curso", "test")
    # should exit with code 1 and explain PIN limitation
    assert r.returncode == 1
    out = r.stdout + r.stderr
    assert "PIN" in out or "pin" in out

if __name__ == "__main__":
    tests = [
        test_info,
        test_certificados_json,
        test_listar_no_crash,
        test_help,
        test_solicitar_pin_http_message,
    ]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"OK  {t.__name__}")
        except Exception as e:
            print(f"FAIL {t.__name__}: {e}")
            failed += 1
    print(f"\n{len(tests)-failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
