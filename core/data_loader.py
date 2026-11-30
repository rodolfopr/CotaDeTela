"""Carregamento e limpeza do dataset de filmes.

Responsabilidade única: transformar o parquet enriquecido em um DataFrame
pronto para vetorização, com títulos de exibição padronizados e sinopses
válidas. Nenhuma lógica de TF-IDF ou similaridade vive aqui.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

# Caminho padrão do parquet, relativo à raiz do projeto
# (core/data_loader.py -> parent=core -> parent=raiz -> data/...)
PARQUET_PADRAO = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "dataset_brazilianmovies.parquet"
)

# Limiar mínimo de caracteres para considerar uma sinopse válida.
# Sinopses muito curtas costumam ser placeholders ("A confirmar", "Sem sinopse").
MIN_CARACTERES_SINOPSE = 20


def _construir_titulo_exibicao(df: pd.DataFrame) -> pd.Series:
    """Prioriza titulo_ptbr; cai para titulo_original; descarta vazios/NaN."""
    ptbr = df.get("titulo_ptbr", pd.Series([None] * len(df), index=df.index))
    original = df.get("titulo_original", pd.Series([None] * len(df), index=df.index))

    ptbr_limpo = ptbr.where(
        ptbr.notna() & (ptbr.astype(str).str.strip() != ""), None
    )
    original_limpo = original.where(
        original.notna() & (original.astype(str).str.strip() != ""), None
    )

    return ptbr_limpo.fillna(original_limpo)


def carregar_dataframe(caminho: Path | str | None = None) -> pd.DataFrame:
    """Lê o parquet e devolve um DataFrame limpo para vetorização.

    Filtros aplicados:
      - remove linhas com sinopse ausente ou vazia;
      - remove sinopses com menos de MIN_CARACTERES_SINOPSE caracteres;
      - remove linhas sem titulo_exibicao (nem PT-BR nem original);
      - cria coluna 'titulo_exibicao' padronizada.

    O índice é resetado para garantir determinismo das recomendações.

    Raises:
        FileNotFoundError: se o parquet não existir no caminho indicado.
    """
    caminho = Path(caminho) if caminho is not None else PARQUET_PADRAO

    if not caminho.exists():
        raise FileNotFoundError(
            f"Parquet não encontrado: {caminho}\n"
            f"Rode o pipeline em data_etl/ para gerá-lo, ou verifique o caminho."
        )

    logger.info("Lendo parquet: %s", caminho)
    df = pd.read_parquet(caminho)

    n_original = len(df)

    # Sinopse válida = não nula, não vazia, e com tamanho mínimo
    df = df[df["sinopse"].notna()].copy()
    df["sinopse"] = df["sinopse"].astype(str).str.strip()
    df = df[df["sinopse"].str.len() >= MIN_CARACTERES_SINOPSE]

    # Título de exibição
    df["titulo_exibicao"] = _construir_titulo_exibicao(df)
    df = df[df["titulo_exibicao"].notna()].reset_index(drop=True)

    logger.info(
        "Filmes carregados: %d (de %d no parquet; removidos %d sem sinopse/título válido)",
        len(df),
        n_original,
        n_original - len(df),
    )

    return df