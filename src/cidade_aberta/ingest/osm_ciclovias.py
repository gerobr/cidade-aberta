"""Ingestion module for DF cycling infrastructure from OpenStreetMap (Overpass API)."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd
import requests
from shapely.geometry import LineString

from cidade_aberta.paths import DATA_RAW

# Primary + fallback mirrors tried in order
_OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]
_OVERPASS_QUERY = """
[out:json][timeout:55];
area["name"="Distrito Federal"]["admin_level"="4"]->.df;
(
  way["highway"="cycleway"](area.df);
  way["highway"="path"]["bicycle"="designated"](area.df);
  way["cycleway"~"track|lane|shared_lane"](area.df);
);
out geom;
"""

_RAW_DIR = DATA_RAW / "osm"
_JSON_PATH = _RAW_DIR / "ciclovias_df.json"
_META_PATH = _RAW_DIR / "ciclovias_df.meta.json"

# EPSG:4674 = SIRGAS 2000 geographic (lat/lon)
_TARGET_CRS = "EPSG:4674"
# UTM zone 23S for length calculation
_UTM_CRS = "EPSG:32723"

_TIPO_MAP = {
    "cycleway": "Ciclovia dedicada",
    "designated": "Ciclovia dedicada",
    "track": "Ciclovia lateral",
    "lane": "Ciclofaixa",
    "shared_lane": "Ciclorrota compartilhada",
    "yes": "Ciclorota",
    "crossing": "Travessia cicloviária",
}


def fetch(force: bool = False, timeout: int = 15) -> Path:
    """Download DF cycling ways from Overpass API and cache locally.

    Args:
        force: Re-download even if cache exists.
        timeout: Per-mirror timeout in seconds. Kept short so a fully-down
            Overpass network fails fast (UI must stay responsive).
    """
    _RAW_DIR.mkdir(parents=True, exist_ok=True)

    if _JSON_PATH.exists() and not force:
        return _JSON_PATH

    last_exc: Exception = RuntimeError("No Overpass mirrors available")
    used_url = _OVERPASS_URLS[0]
    for url in _OVERPASS_URLS:
        try:
            resp = requests.post(url, data={"data": _OVERPASS_QUERY}, timeout=timeout)
            resp.raise_for_status()
            used_url = url
            break
        except requests.RequestException as exc:
            last_exc = exc
            continue
    else:
        raise last_exc

    _JSON_PATH.write_bytes(resp.content)

    meta = {
        "fonte_url": used_url,
        "query": _OVERPASS_QUERY.strip(),
        "data_coleta": datetime.now(UTC).isoformat(),
        "hash_sha256": hashlib.sha256(resp.content).hexdigest(),
        "tamanho_bytes": len(resp.content),
        "descricao": "Malha cicloviária do DF — OpenStreetMap via Overpass API",
        "licenca": "ODbL 1.0 (OpenStreetMap contributors)",
    }
    _META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2))

    return _JSON_PATH


def parse(path: Path) -> gpd.GeoDataFrame:
    """Parse Overpass JSON into a GeoDataFrame with km length per segment.

    Returns GeoDataFrame in EPSG:4674 (SIRGAS 2000 geographic).
    """
    data = json.loads(path.read_text())

    features = []
    for way in data.get("elements", []):
        if way["type"] != "way" or "geometry" not in way:
            continue
        coords = [(pt["lon"], pt["lat"]) for pt in way["geometry"]]
        if len(coords) < 2:
            continue

        tags = way.get("tags", {})
        highway = tags.get("highway", "")
        cycleway_tag = tags.get("cycleway", "")
        bicycle_tag = tags.get("bicycle", "")

        # Determine tipo: prefer highway=cycleway, then cycleway=*, then bicycle=*
        if highway == "cycleway":
            tipo_key = "cycleway"
        elif cycleway_tag:
            tipo_key = cycleway_tag
        elif bicycle_tag:
            tipo_key = bicycle_tag
        else:
            tipo_key = ""

        features.append(
            {
                "geometry": LineString(coords),
                "osm_id": way["id"],
                "nome": tags.get("name", ""),
                "tipo_osm": tipo_key,
                "tipologia": _TIPO_MAP.get(tipo_key, "Outro"),
                "superficie": tags.get("surface", ""),
                "maxspeed": tags.get("maxspeed", ""),
            }
        )

    gdf = gpd.GeoDataFrame(features, crs="EPSG:4326")
    # Calculate length in km using UTM projection
    gdf["km"] = gdf.to_crs(_UTM_CRS).geometry.length / 1000
    return gdf.to_crs(_TARGET_CRS)
