"""Ingestion module for Portal da Transparência DF — Licitações (dados.df.gov.br).

Downloads annual licitações CSVs and filters to mobility-related organs (DER-DF, SEMOB).
Cycling-related rows are flagged via keyword match on the Objeto field.
"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

from cidade_aberta.paths import DATA_PROCESSED, DATA_RAW

_RAW_DIR = DATA_RAW / "transparencia"
_PROCESSED_DIR = DATA_PROCESSED / "transparencia"
_PROCESSED_PATH = _PROCESSED_DIR / "licitacoes_mobilidade.parquet"
_PROCESSED_META_PATH = _PROCESSED_DIR / "licitacoes_mobilidade.meta.json"

# Annual CSV URLs from the CKAN dataset (updated quarterly)
_URLS: dict[int, str] = {
    2022: (
        "https://dados.df.gov.br/dataset/11fe6055-87ea-4dfb-9c8c-b613589c30d7"
        "/resource/b350a8c3-e640-4f22-af71-ce5594780c0a/download/licitacoes2022.csv"
    ),
    2023: (
        "https://dados.df.gov.br/dataset/11fe6055-87ea-4dfb-9c8c-b613589c30d7"
        "/resource/1f0b89fe-e370-4c0d-babe-4c2c3ea7ce07/download/licitacoes20203.csv"
    ),
    2024: (
        "https://dados.df.gov.br/dataset/11fe6055-87ea-4dfb-9c8c-b613589c30d7"
        "/resource/5fa10dee-d3af-4338-b86a-228577bbb8b1/download/licitacoes2024.csv"
    ),
    2025: (
        "https://dados.df.gov.br/dataset/11fe6055-87ea-4dfb-9c8c-b613589c30d7"
        "/resource/1bc51cae-a89c-4331-a9ac-7a93837fec51/download/licitacoes2025.csv"
    ),
}

# Substring filters for organs responsible for cycling/mobility infrastructure
# Organ names vary slightly across years ("EDF-SECRETARIA..." vs "SECRETARIA DE..."),
# so we match substrings rather than exact strings.
_ORGAOS_MOBILIDADE: list[str] = [
    "ESTRADAS DE RODAGEM",  # DER-DF
    "TRANSPORTE E MOBILIDADE",  # SEMOB / Secretaria de Transporte e Mobilidade
]

# Keywords in Objeto that indicate cycling infrastructure
_KEYWORDS_CICLOVIAS: list[str] = [
    "CICLOVI",  # ciclovia, ciclovias
    "CICLOFAIX",  # ciclofaixa, ciclofaixas
    "CICLORROTA",
    "MOBILIDADE ATIVA",
]

_COLUMN_RENAME: dict[str, str] = {
    "Nº da Licitação": "numero_licitacao",
    "Modalidade": "modalidade",
    "Situação": "situacao",
    "Órgão": "orgao",
    "Código COMPRASNET": "codigo_comprasnet",
    "Tipo": "tipo",
    "Objeto": "objeto",
    "Edital": "edital_url",
    "Total Homologado": "total_homologado_str",
}


def _parse_brl(value: str) -> float:
    """Convert Brazilian currency string (e.g. '1.234,56') to float."""
    if not value or pd.isna(value):
        return 0.0
    return float(str(value).strip().replace(".", "").replace(",", "."))


def fetch(years: list[int] | None = None, force: bool = False) -> Path:
    """Download licitações CSVs to data/raw/transparencia/.

    Args:
        years: list of years to download (default: all available).
        force: re-download even if file already exists.

    Returns:
        Path to the raw directory containing the downloaded CSVs.
    """
    _RAW_DIR.mkdir(parents=True, exist_ok=True)
    target_years = years or list(_URLS.keys())

    for year in target_years:
        if year not in _URLS:
            continue
        csv_path = _RAW_DIR / f"licitacoes{year}.csv"
        if csv_path.exists() and not force:
            continue
        try:
            resp = requests.get(_URLS[year], timeout=120)
            resp.raise_for_status()
        except requests.RequestException as exc:
            # Missing year (e.g. 2025 not yet published) — skip gracefully
            print(f"[transparencia_licitacoes] skipping {year}: {exc}")
            continue

        csv_path.write_bytes(resp.content)
        meta = {
            "fonte_url": _URLS[year],
            "data_coleta": datetime.now(UTC).isoformat(),
            "hash_sha256": hashlib.sha256(resp.content).hexdigest(),
            "tamanho_bytes": len(resp.content),
            "ano": year,
            "descricao": f"Licitações GDF {year} — Portal da Transparência DF",
        }
        (_RAW_DIR / f"licitacoes{year}.meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2)
        )

    return _RAW_DIR


def parse(raw_dir: Path) -> pd.DataFrame:
    """Read all downloaded CSVs, filter to mobility organs, and normalize.

    Adds columns:
      - ano: int — year extracted from filename
      - total_homologado: float — value in BRL
      - relacionado_ciclovia: bool — True if Objeto mentions cycling infrastructure

    Returns a DataFrame of mobility-sector licitações (DER-DF + SEMOB).
    """
    frames: list[pd.DataFrame] = []

    for csv_path in sorted(raw_dir.glob("licitacoes????.csv")):
        try:
            year = int(csv_path.stem.replace("licitacoes", ""))
        except ValueError:
            year = 0

        # Row 0 is the dataset title; row 1 is the actual header
        df = pd.read_csv(
            csv_path,
            sep=";",
            encoding="utf-8-sig",
            skiprows=1,
            header=0,
            dtype=str,
            on_bad_lines="skip",
        )
        df = df.rename(columns=_COLUMN_RENAME)

        # Keep only columns we renamed (drop any trailing empty columns)
        keep = [c for c in _COLUMN_RENAME.values() if c in df.columns]
        df = df[keep].copy()

        # Filter to mobility organs via substring match
        mask = df["orgao"].str.upper().apply(lambda o: any(k in str(o) for k in _ORGAOS_MOBILIDADE))
        df = df[mask].copy()

        if df.empty:
            continue

        df["ano"] = year
        df["total_homologado"] = df["total_homologado_str"].apply(_parse_brl)
        df["relacionado_ciclovia"] = (
            df["objeto"].str.upper().apply(lambda o: any(k in str(o) for k in _KEYWORDS_CICLOVIAS))
        )

        frames.append(df)

    if not frames:
        return pd.DataFrame()

    result = pd.concat(frames, ignore_index=True)
    result = result.drop(columns=["total_homologado_str"], errors="ignore")
    return result


def fetch_and_parse(years: list[int] | None = None) -> pd.DataFrame:
    """Convenience: fetch then parse. Caches processed output to parquet."""
    if _PROCESSED_PATH.exists():
        return pd.read_parquet(_PROCESSED_PATH)

    raw_dir = fetch(years=years)
    df = parse(raw_dir)

    if not df.empty:
        _PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        df.to_parquet(_PROCESSED_PATH, index=False)
        meta = {
            "data_processamento": datetime.now(UTC).isoformat(),
            "total_registros": len(df),
            "total_ciclovias": int(df["relacionado_ciclovia"].sum()),
            "anos": sorted(df["ano"].unique().tolist()),
        }
        _PROCESSED_META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2))

    return df


if __name__ == "__main__":
    import sys

    print("Baixando licitações do Portal da Transparência DF...")
    df = fetch_and_parse()
    print(f"Total licitações mobilidade: {len(df)}")
    print(f"  Relacionadas a ciclovia: {df['relacionado_ciclovia'].sum()}")
    print("\nPor ano:")
    print(
        df.groupby("ano")["total_homologado"]
        .agg(["count", "sum"])
        .rename(columns={"count": "n_licitacoes", "sum": "total_R$"})
    )
    print("\nCiclovias:")
    cic = df[df["relacionado_ciclovia"]]
    if cic.empty:
        print("  Nenhuma encontrada.")
    else:
        for _, row in cic.iterrows():
            print(f"  [{row['ano']}] {row['orgao']} — R$ {row['total_homologado']:,.0f}")
            print(f"    {row['objeto'][:120]}...")
    sys.exit(0)
