#!/usr/bin/env python3
"""Compatibility wrapper — the canonical GenRank API v2 builder is ../build_data.py.

Run either:
    GENRANK_API_KEY=... python3 build_data.py
    GENRANK_API_KEY=... python3 scripts/build_data.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build_data import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
