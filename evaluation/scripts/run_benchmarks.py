"""Convenience wrapper; makes backend package importable from the repo root."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.evaluation.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
