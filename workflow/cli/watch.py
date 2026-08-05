import argparse
import subprocess
import sys
import threading
from pathlib import Path

from workflow.cli.common import repo_root

def run_latexmk(root: Path, tex_file: Path, texdir: Path, outdir: Path):
    """Run latexmk in watch mode."""
    log_file = outdir / "latexmk.log"
    if log_file.exists():
        log_file.unlink()

    print(f"Latexmk output redirected afresh to: {log_file}", file=sys.stderr)

    try:
        with open(log_file, "w") as f:
            subprocess.run(
                [
                    "latexmk",
                    "-pvc",
                    "-lualatex",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    "-outdir=" + str(outdir),
                    str(tex_file),
                ],
                cwd=str(texdir),
                stdout=f,
                stderr=subprocess.STDOUT,
            )
    except KeyboardInterrupt:
        pass

def run_entr(root: Path, watch_path: Path, maintex: Path):
    """Run entr to watch for changes."""

    rel_watch_path = watch_path.relative_to(root)
    dest_path = maintex.with_suffix(".pdf")

    print(f"\n=== ENTR DIAGNOSTICS ===", file=sys.stderr)
    print(f"Root directory: {root}", file=sys.stderr)
    print(f"Watching file: {watch_path}", file=sys.stderr)
    print(f"File exists: {watch_path.exists()}", file=sys.stderr)
    print(f"Destination: {dest_path}", file=sys.stderr)
    print(f"Command: entr cp {watch_path} {dest_path}", file=sys.stderr)
    print(f"========================\n", file=sys.stderr)

    # Echo the file path to watch
    p_echo = subprocess.Popen(
        ["echo", str(rel_watch_path)],
        cwd=str(root),
        stdout=subprocess.PIPE,
        text=True,
    )
    p_entr = subprocess.Popen(
        [
            "entr",
            "cp",
            str(watch_path),
            str(dest_path),
        ],
        cwd=str(root),
        stdin=p_echo.stdout,
        stdout=sys.stderr,
        stderr=sys.stderr,
    )

    assert p_echo.stdout is not None
    p_echo.stdout.close()

    try:
        p_entr.wait()
    except KeyboardInterrupt:
        p_entr.terminate()

def main():
    ap = argparse.ArgumentParser(
        description="Watch mode for LaTeX compilation using latexmk"
    )
    ap.add_argument("--maintex", default="cllt")

    args = ap.parse_args()

    root = repo_root()
    texdir = root / "latex"
    outdir = texdir / ".build"
    watch_path = (outdir / args.maintex).with_suffix(".pdf")
    maintex = (texdir / args.maintex).with_suffix(".tex")

    if not maintex.exists():
        print(f"Error: {str(maintex)} not found", file=sys.stderr)
        raise SystemExit(1)
    elif not watch_path.exists():
        print(f"Error: {str(watch_path)} not found. Run wf-run first.", file=sys.stderr)
        raise SystemExit(1)

    print("Starting latexmk and entr watch modes...", file=sys.stderr)
    print("Press Ctrl+C to stop\n", file=sys.stderr)

    # Start both processes in separate threads
    latexmk_thread = threading.Thread(target=run_latexmk,
                                      args=(root,
                                            maintex,
                                            texdir,
                                            outdir))
    entr_thread = threading.Thread(target=run_entr,
                                   args=(root,
                                         watch_path,
                                         maintex))

    latexmk_thread.start()
    entr_thread.start()

    try:
        # Wait for both threads
        latexmk_thread.join()
        entr_thread.join()
    except KeyboardInterrupt:
        print("\nShutting down...", file=sys.stderr)
        raise SystemExit(0)

