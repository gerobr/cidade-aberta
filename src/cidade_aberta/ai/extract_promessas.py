"""Extract mobility promises from government plans using Claude API.

Usage:
    uv run python -m cidade_aberta.ai.extract_promessas

Output: data/processed/tse/promessas_mobilidade.json
        data/processed/tse/promessas_mobilidade.meta.json
"""

import json
from datetime import UTC, datetime

import anthropic

from cidade_aberta.ingest.tse_planos_gov import fetch, parse
from cidade_aberta.paths import DATA_PROCESSED

_OUTPUT_DIR = DATA_PROCESSED / "tse"
_OUTPUT_PATH = _OUTPUT_DIR / "promessas_mobilidade.json"
_META_PATH = _OUTPUT_DIR / "promessas_mobilidade.meta.json"

_SYSTEM_PROMPT = """\
Você é um analista de políticas públicas especializado em mobilidade urbana.
Extraia do texto fornecido TODAS as promessas relacionadas à mobilidade urbana
(ciclovias, ciclofaixas, ônibus, metrô, BRT, VLT, tarifa, subsídio, calçadas, acessibilidade).

Retorne APENAS um JSON válido com o seguinte schema, sem texto adicional:
{
  "promessas": [
    {
      "tema": string,          // ex: "ciclovia", "tarifa", "metrô", "BRT"
      "descricao": string,     // resumo claro da promessa
      "meta_quantitativa": string | null,  // ex: "200 km", "R$ 161 milhões", null se não houver
      "prazo": string | null,  // ex: "2023-2026", "primeiro ano", null se não houver
      "trecho_original": string  // trecho exato do texto que originou a promessa (máx 300 chars)
    }
  ]
}
"""


def extract_promessas(texto: str, candidato: str) -> list[dict]:  # type: ignore[type-arg]
    """Call Claude API to extract mobility promises from plan text.

    Never call this without human review of the output before publishing.
    """
    client = anthropic.Anthropic()

    # Split into chunks to fit context — each ~20k chars
    chunk_size = 20_000
    chunks = [texto[i : i + chunk_size] for i in range(0, len(texto), chunk_size)]

    all_promessas = []
    for i, chunk in enumerate(chunks, 1):
        print(f"  Processando chunk {i}/{len(chunks)} ({len(chunk):,} chars)...")
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4096,
            system=_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Candidato: {candidato}\n\nTrecho do plano de governo:\n\n{chunk}"
                    ),
                }
            ],
        )
        raw = message.content[0].text.strip()
        # Strip markdown code blocks if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        parsed = json.loads(raw)
        all_promessas.extend(parsed.get("promessas", []))

    return all_promessas


def run() -> None:
    """Fetch PDFs, extract promises, save to interim. Requires human review after."""
    _OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if _OUTPUT_PATH.exists():
        print(f"Output já existe em {_OUTPUT_PATH}. Delete para re-extrair.")
        return

    print("Baixando PDFs do TSE...")
    pdfs = fetch()

    resultado = {}
    for candidato, pdf_path in pdfs.items():
        print(f"\nExtraindo promessas de: {candidato}")
        texto = parse(pdf_path)
        promessas = extract_promessas(texto, candidato)
        resultado[candidato] = promessas
        print(f"  {len(promessas)} promessas encontradas")

    _OUTPUT_PATH.write_text(json.dumps(resultado, ensure_ascii=False, indent=2))

    meta = {
        "data_extracao": datetime.now(UTC).isoformat(),
        "modelo": "claude-haiku-4-5-20251001",
        "candidatos": list(resultado.keys()),
        "total_promessas": {k: len(v) for k, v in resultado.items()},
        "status": "REQUER_REVISAO_HUMANA",
        "aviso": (
            "Output gerado por IA. Não publicar sem validação humana contra os PDFs originais."
        ),
    }
    _META_PATH.write_text(json.dumps(meta, ensure_ascii=False, indent=2))

    print(f"\nSalvo em {_OUTPUT_PATH}")
    print("IMPORTANTE: revise o output contra os PDFs antes de usar.")


if __name__ == "__main__":
    run()
