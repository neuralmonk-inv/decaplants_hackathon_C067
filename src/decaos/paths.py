"""Repository paths. Token file is never required here."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
DOCS = ROOT / "docs"
TOOLS = ROOT / "tools"
SUBMISSION = ROOT / "submission"
EXPERIMENTS = ROOT / "experiments"
