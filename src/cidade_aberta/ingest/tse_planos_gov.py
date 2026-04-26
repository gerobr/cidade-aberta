"""Ingestion module for TSE 2022 government plans (cdn.tse.jus.br)."""

import hashlib
import io
import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pdfplumber
import requests

from cidade_aberta.paths import DATA_RAW

_ZIP_URL = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/proposta_governo/proposta_governo_2022_DF.zip"
)
_RAW_DIR = DATA_RAW / "tse"

# Governor candidates: SQ_CANDIDATO -> display name
CANDIDATOS_GOVERNADOR = {
    "70001651044": "Ibaneis Rocha",
    "70001597108": "Leandro Grass",
}


def fetch() -> dict[str, Path]:
    """Download TSE 2022 DF proposals ZIP and extract governor PDFs.

    Returns a dict mapping candidate name to local PDF path.
    """
    _RAW_DIR.mkdir(parents=True, exist_ok=True)

    zip_path = _RAW_DIR / "proposta_governo_2022_DF.zip"
    if not zip_path.exists():
        resp = requests.get(_ZIP_URL, timeout=120)
        resp.raise_for_status()
        zip_path.write_bytes(resp.content)

        meta = {
            "fonte_url": _ZIP_URL,
            "data_coleta": datetime.now(UTC).isoformat(),
            "hash_sha256": hashlib.sha256(resp.content).hexdigest(),
            "tamanho_bytes": len(resp.content),
            "descricao": "Propostas de governo TSE 2022 — Distrito Federal",
        }
        (_RAW_DIR / "proposta_governo_2022_DF.meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2)
        )

    result: dict[str, Path] = {}
    with zipfile.ZipFile(zip_path) as z:
        for sq, nome in CANDIDATOS_GOVERNADOR.items():
            zip_entry = f"DF/2022DF{sq}.pdf"
            pdf_path = _RAW_DIR / f"plano_gov_2022_{sq}.pdf"
            if not pdf_path.exists():
                pdf_path.write_bytes(z.read(zip_entry))
            result[nome] = pdf_path

    return result


def parse(path: Path) -> str:
    """Extract full text from a government plan PDF."""
    if path.suffix == ".zip":
        # Allow passing a ZIP directly (useful for testing)
        with zipfile.ZipFile(path) as z:
            pdf_names = [n for n in z.namelist() if n.endswith(".pdf") and "leiame" not in n]
            if not pdf_names:
                raise ValueError(f"No PDF found in {path}")
            pdf_bytes = z.read(pdf_names[0])
            return _extract_text(io.BytesIO(pdf_bytes))

    with open(path, "rb") as f:
        return _extract_text(f)


def _extract_text(source: io.BytesIO | object) -> str:
    with pdfplumber.open(source) as pdf:
        pages = [p.extract_text() or "" for p in pdf.pages]
    return "\n\n".join(pages)
