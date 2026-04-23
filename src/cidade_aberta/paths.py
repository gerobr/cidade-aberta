"""Centralized path constants for the project."""

from pathlib import Path

# Project root (where pyproject.toml lives)
ROOT = Path(__file__).parent.parent.parent

# Data directories
DATA = ROOT / "data"
DATA_RAW = DATA / "raw"
DATA_INTERIM = DATA / "interim"
DATA_PROCESSED = DATA / "processed"

# Documentation
DOCS = ROOT / "docs"

# Notebooks
NOTEBOOKS = ROOT / "notebooks"
