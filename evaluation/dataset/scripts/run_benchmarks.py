# evaluation/dataset/scripts/run_benchmarks.py
from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

main = importlib.import_module("app.evaluation.cli").main

if __name__ == "__main__":
    raise SystemExit(main())
