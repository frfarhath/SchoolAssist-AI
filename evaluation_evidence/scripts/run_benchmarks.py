# evaluation_evidence/scripts/run_benchmarks.py
from __future__ import annotations
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))
from app.evaluation.cli import main
if __name__ == "__main__":
    raise SystemExit(main())
