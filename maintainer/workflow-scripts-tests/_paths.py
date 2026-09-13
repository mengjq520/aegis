"""Shared path anchors for workflow script unit tests."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = REPO_ROOT / "workflows" / "scripts"
FIXTURES = SCRIPTS / "fixtures"
