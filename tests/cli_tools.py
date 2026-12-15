import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def run_tool(script: str, *args: str, stdin: str | None = None,
             timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(PROJECT_ROOT / script), *args],
                          input=stdin, capture_output=True, text=True, timeout=timeout)


def assert_clean_exit(result: subprocess.CompletedProcess[str]) -> None:
    output = result.stdout + result.stderr
    assert "Traceback" not in output, output
    assert result.returncode == 0, output
