#!/usr/bin/env python3
"""Fail on actionable pyflakes errors while reporting existing unused warnings."""

from __future__ import annotations

import subprocess
import sys
import re
from pathlib import Path


PATHS = (
    "loci_engine", "rag", "coordination_bus",
    "scripts/build_push_guide_pdf.py", "scripts/check_push_lint.py",
)
BASELINE = Path(__file__).with_name("pyflakes_baseline.txt")
DIAGNOSTIC = re.compile(r"^(.+?):\d+:\d+: (.+)$")


def main() -> int:
    result = subprocess.run(
        [sys.executable, "-m", "pyflakes", *PATHS],
        text=True,
        capture_output=True,
        check=False,
    )
    diagnostics = (result.stdout + result.stderr).splitlines()
    known = set(BASELINE.read_text(encoding="utf-8").splitlines())
    actionable = []
    for line in diagnostics:
        match = DIAGNOSTIC.match(line)
        normalized = f"{match.group(1)}: {match.group(2)}" if match else line
        if normalized not in known:
            actionable.append(line)
    if actionable:
        print("\n".join(actionable), file=sys.stderr)
        return 1
    if result.returncode not in (0, 1):
        print(f"pyflakes failed with exit code {result.returncode}", file=sys.stderr)
        return result.returncode
    print(f"pyflakes: no new errors ({len(diagnostics)} known unused warnings)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
