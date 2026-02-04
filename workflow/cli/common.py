from __future__ import annotations

from pathlib import Path
import subprocess


def repo_root(start: Path | None = None) -> Path:
    start = (start or Path.cwd()).resolve()
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(start),
            text=True,
            stderr=subprocess.STDOUT,
        ).strip()
    except subprocess.CalledProcessError as e:
        msg = (e.output or "").strip()
        raise SystemExit(f"Not inside a git repo (starting at {start}).\n{msg}") from None

    return Path(out).resolve()
