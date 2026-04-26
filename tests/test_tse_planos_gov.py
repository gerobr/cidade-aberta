"""Tests for TSE government plans ingest."""

from pathlib import Path

import pytest

from cidade_aberta.ingest.tse_planos_gov import parse

_TEST_ZIP = Path("/tmp/proposta_gov_2022_DF.zip")


@pytest.fixture
def zip_path() -> Path:
    if not _TEST_ZIP.exists():
        pytest.skip("Test ZIP not available — run fetch() first")
    return _TEST_ZIP


def test_parse_returns_string(zip_path: Path) -> None:
    text = parse(zip_path)
    assert isinstance(text, str)
    assert len(text) > 1000


def test_parse_contains_mobility_keywords(zip_path: Path) -> None:
    text = parse(zip_path).lower()
    keywords = ["ciclovi", "transport", "mobilidade", "metro", "ônibus"]
    assert any(k in text for k in keywords)
