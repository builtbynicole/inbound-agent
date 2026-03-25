#!/usr/bin/env python3
"""Wrapper script for seed imports."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from triage_agent.cli.import_seed_data import main


if __name__ == "__main__":
    main()
