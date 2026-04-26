"""Tests for SEMOB cycling infrastructure ingest."""

from pathlib import Path

import geopandas as gpd
import pytest

from cidade_aberta.ingest.semob_ciclovias import parse

_TEST_ZIP = Path("/tmp/malha_test.zip")


@pytest.fixture
def sample_zip() -> Path:
    if not _TEST_ZIP.exists():
        pytest.skip("Test ZIP not available — run fetch() first")
    return _TEST_ZIP


def test_parse_returns_geodataframe(sample_zip: Path) -> None:
    assert isinstance(parse(sample_zip), gpd.GeoDataFrame)


def test_parse_crs(sample_zip: Path) -> None:
    assert parse(sample_zip).crs.to_epsg() == 4674


def test_parse_columns(sample_zip: Path) -> None:
    gdf = parse(sample_zip)
    for col in ("nome_trecho", "tipologia", "km", "ra", "geometry"):
        assert col in gdf.columns


def test_parse_row_count(sample_zip: Path) -> None:
    assert len(parse(sample_zip)) == 1354


def test_parse_total_km(sample_zip: Path) -> None:
    total = parse(sample_zip)["km"].sum()
    assert 470 < total < 490
