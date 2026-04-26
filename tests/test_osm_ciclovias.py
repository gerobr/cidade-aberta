"""Tests for OSM cycling infrastructure ingest (Overpass API)."""

from pathlib import Path

import geopandas as gpd
import pytest

from cidade_aberta.ingest.osm_ciclovias import parse

_TEST_JSON = Path("/tmp/ciclovias_osm_test.json")


@pytest.fixture
def sample_json() -> Path:
    if not _TEST_JSON.exists():
        pytest.skip("Test JSON not available — run fetch() first")
    return _TEST_JSON


def test_parse_returns_geodataframe(sample_json: Path) -> None:
    assert isinstance(parse(sample_json), gpd.GeoDataFrame)


def test_parse_crs(sample_json: Path) -> None:
    assert parse(sample_json).crs.to_epsg() == 4674


def test_parse_columns(sample_json: Path) -> None:
    gdf = parse(sample_json)
    for col in ("osm_id", "nome", "tipologia", "km", "geometry"):
        assert col in gdf.columns


def test_parse_nonempty(sample_json: Path) -> None:
    assert len(parse(sample_json)) > 0


def test_parse_km_positive(sample_json: Path) -> None:
    gdf = parse(sample_json)
    assert (gdf["km"] > 0).all()


def test_parse_tipologia_values(sample_json: Path) -> None:
    gdf = parse(sample_json)
    valid = {
        "Ciclovia dedicada",
        "Ciclovia lateral",
        "Ciclofaixa",
        "Ciclorrota compartilhada",
        "Ciclorota",
        "Travessia cicloviária",
        "Outro",
    }
    assert set(gdf["tipologia"].unique()).issubset(valid)
