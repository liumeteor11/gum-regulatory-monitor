"""Unified quality gate for the prototype.

Runs format check, lint, typecheck, tests and a compile/import check in a fixed
order. A green gate is the only meaning of "checked" used in delivery cards.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_step(label: str, command: list[str]) -> None:
    print(f"\n== {label} ==", flush=True)
    print("$ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    steps: list[tuple[str, list[str]]] = [
        ("format", [sys.executable, "-m", "ruff", "format", "--check", "."]),
        ("lint", [sys.executable, "-m", "ruff", "check", "."]),
        ("typecheck", [sys.executable, "-m", "mypy", "app"]),
        ("unit + integration tests", [sys.executable, "-m", "pytest", "-m", "not e2e"]),
        ("build (compile all)", [sys.executable, "-m", "compileall", "-q", "app"]),
    ]
    for label, command in steps:
        run_step(label, command)
    print("\nquality gate: PASS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
