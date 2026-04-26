"""Ingestion module for SEMOB cycling infrastructure data (dados.df.gov.br)."""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd
import requests

from cidade_aberta.paths import DATA_RAW

_DOWNLOAD_URL = (
    "https://dados.df.gov.br/dataset/fd25e5c5-5a60-414c-91b7-0c9f3503eca1"
    "/resource/ad604a52-86b5-4640-a01d-e73eacc53b5c/download/malha.zip"
)
_RAW_DIR = DATA_RAW / "semob"
_ZIP_PATH = _RAW_DIR / "malha_cicloviaria_set2018.zip"
_META_PATH = _RAW_DIR / "malha_cicloviaria_set2018.meta.json"

# EPSG:4674 = SIRGAS 2000 geographic (lat/lon), standard for Brazilian spatial data
_TARGET_CRS = "EPSG:4674"

_COLUMN_RENAME = {
    "NomeTrecho": "nome_trecho",
    "Tipologia": "tipologia",
    "Localizaç": "localizacao",
    "Sentido": "sentido",
    "Segregacao": "segregacao",
    "Largura": "largura",
    "LinearPerc": "linear_perc",
    "LinearLarg": "linear_larg",
    "Acessibili": "acessibilidade",
    "Continuida": "continuidade",
    "Sombreamen": "sombreamento",
    "Pavimento": "pavimento",
    "Iluminacao": "iluminacao",
    "InterfFís": "interf_fisica",
    "InterfModo": "interf_modal",
    "SinVerCruz": "sin_vert_cruzamento",
    "SinHorCruz": "sin_horiz_cruzamento",
    "SinVerInfr": "sin_vert_infra",
    "SinHorInfr": "sin_horiz_infra",
    "Nota Final": "nota_final",
    "km": "km",
    "Contagem": "contagem",
    "Ano": "ano",
    "RA": "ra",
}


def fetch() -> Path:
    """Download the cycling infrastructure ZIP from dados.df.gov.br."""
    _RAW_DIR.mkdir(parents=True, exist_ok=True)

    if _ZIP_PATH.exists():
        return _ZIP_PATH

    response = requests.get(_DOWNLOAD_URL, timeout=60)
    response.raise_for_status()

    _ZIP_PATH.write_bytes(response.content)

    file_hash = hashlib.sha256(response.content).hexdigest()
    meta = {
        "fonte_url": _DOWNLOAD_URL,
        "data_coleta": datetime.now(UTC).isoformat(),
        "hash_sha256": file_hash,
        "tamanho_bytes": len(response.content),
        "descricao": "Malha Cicloviária Georreferenciada DF — setembro 2018",
    }
    _META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2))

    return _ZIP_PATH


def parse(path: Path) -> gpd.GeoDataFrame:
    """Parse the cycling infrastructure shapefile into a GeoDataFrame.

    Reprojects to EPSG:4674 (SIRGAS 2000 geographic) and renames columns to snake_case PT-BR.
    """
    gdf = gpd.read_file(path)
    gdf = gdf.to_crs(_TARGET_CRS)
    gdf = gdf.rename(columns=_COLUMN_RENAME)
    return gdf
