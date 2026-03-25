#!/usr/bin/env python3
"""Wrapper script for integration verification."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from triage_agent.cli.verify_integrations import main


if __name__ == "__main__":
    main()
