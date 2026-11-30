"""Vetorização TF-IDF e cálculo de similaridade de cosseno.

Responsabilidade única: receber um DataFrame já limpo (com coluna 'sinopse')
e produzir a matriz de similaridade + função de recomendação.
Nenhum I/O de disco aqui.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import nltk
from nltk.corpus import stopwords

import numpy as np
from scipy.sparse import csr_matrix

import unicodedata

logger = logging.getLogger(__name__)


# Parâmetros do TF-IDF, escolhidos com base no experimento em tests/test_core_result.md:
#   stop_words=STOP_WORDS_PT -> lista NLTK PT-BR normalizada sem acentos
#   strip_accents="unicode"  -> unifica "ação" e "acao"
#   ngram_range=(1, 1)       -> unigramas: bigramas não trouxeram ganho (0.166 vs 0.171)
#   min_df=2                 -> min_df=1 degradou score em 58% (0.171 → 0.071)
#   max_df=0.6               -> filtra termos genéricos sem esvaziar vocabulário
#   sublinear_tf=True        -> suaviza TF (log) para evitar viés por repetição

nltk.download("stopwords", quiet=True)

def _sem_acento(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", s)
        if not unicodedata.combining(c)
    )

STOP_WORDS_PT = list({_sem_acento(w) for w in stopwords.words("portuguese")})

PARAMS_TFIDF: dict = dict(
    stop_words=STOP_WORDS_PT,
    strip_accents="unicode",
    lowercase=True,
    ngram_range=(1, 1),
    min_df=2,
    max_df=0.6,
    sublinear_tf=True,
)

@dataclass
class ModeloSimilaridade:
    """Artefato produzido pela vetorização, reutilizável em várias consultas."""

    df: pd.DataFrame
    matriz_similaridade: np.ndarray  # N x N, float
    tfidf: TfidfVectorizer
    matriz_tfidf: csr_matrix      # N x V, esparsa


def construir_modelo(df: pd.DataFrame) -> ModeloSimilaridade:
    """Vetoriza as sinopses e calcula a matriz de similaridade N x N.

    Args:
        df: DataFrame já limpo por core.data_loader.carregar_dataframe.

    Returns:
        ModeloSimilaridade com df, matriz de cosseno, vetorizador e matriz TF-IDF.
    """
    if "sinopse" not in df.columns:
        raise ValueError("DataFrame sem coluna 'sinopse'.")
    if df.empty:
        raise ValueError("DataFrame vazio: nenhuma sinopse para vetorizar.")

    logger.info("Vetorizando %d sinopses com TF-IDF...", len(df))
    tfidf = TfidfVectorizer(**PARAMS_TFIDF)
    matriz_tfidf = tfidf.fit_transform(df["sinopse"])

    logger.info(
        "Vocabulário: %d termos. Calculando matriz de cosseno (%d x %d)...",
        len(tfidf.vocabulary_),
        len(df),
        len(df),
    )
    matriz_similaridade = cosine_similarity(matriz_tfidf, matriz_tfidf)

    return ModeloSimilaridade(
        df=df,
        matriz_similaridade=matriz_similaridade,
        tfidf=tfidf,
        matriz_tfidf=matriz_tfidf,
    )


def _localizar_indice(titulo: str, df: pd.DataFrame) -> int:
    """Busca exata por titulo_exibicao. Levanta ValueError se não encontrar."""
    match = df[df["titulo_exibicao"] == titulo]
    if match.empty:
        raise ValueError(f"Título não encontrado: {titulo!r}")
    if len(match) > 1:
        logger.warning(
            "Múltiplos filmes com título %r (índices %s); usando o primeiro.",
            titulo,
            list(match.index),
        )
    return int(match.index[0])


def recomendar(
    titulo: str,
    modelo: ModeloSimilaridade,
    top_n: int = 5,
) -> list[dict]:
    """Devolve os top_n filmes mais similares ao título informado.

    O próprio filme é sempre excluído. Empates são desfeitos pelo índice
    original (determinístico).

    Returns:
        Lista de dicts com: titulo, sinopse, poster_url, score.

    Raises:
        ValueError: se o título não existir no DataFrame.
    """
    df = modelo.df
    idx = _localizar_indice(titulo, df)

    scores = [
        (i, float(modelo.matriz_similaridade[idx, i]))
        for i in range(len(df))
        if i != idx
    ]
    # Desempate determinístico: maior score, depois menor índice
    scores.sort(key=lambda x: (-x[1], x[0]))
    scores = scores[:top_n]

    recomendacoes = []
    for i, score in scores:
        row = df.loc[i]
        poster = row.get("poster_url")
        sinopse = row.get("sinopse")

        recomendacoes.append(
            {
                "titulo": row["titulo_exibicao"],
                "sinopse": None if pd.isna(sinopse) else sinopse,
                "poster_url": None if pd.isna(poster) or not poster else poster,
                "score": score,
            }
        )
    return recomendacoes


def detalhes_filme(titulo: str, modelo: ModeloSimilaridade) -> dict | None:
    """Devolve os dados completos de um filme, ou None se não encontrado."""
    match = modelo.df[modelo.df["titulo_exibicao"] == titulo]
    if match.empty:
        return None
    return match.iloc[0].to_dict()

def explicar_similaridade(
    titulo_a: str,
    titulo_b: str,
    modelo: ModeloSimilaridade,
    top_termos: int = 8,
) -> dict:
    """Explica por que dois filmes têm o score de similaridade calculado.

    Retorna:
        {
          "score": float,
          "termos_comuns": [(termo, peso_a, peso_b, contribuicao), ...]
        }
    onde contribuicao = peso_a * peso_b (parcela do produto interno).
    """
    idx_a = _localizar_indice(titulo_a, modelo.df)
    idx_b = _localizar_indice(titulo_b, modelo.df)

    vec_a = modelo.matriz_tfidf[idx_a].toarray().ravel()
    vec_b = modelo.matriz_tfidf[idx_b].toarray().ravel()

    produto = vec_a * vec_b
    indices_relevantes = produto.nonzero()[0]

    # Inverte o vocabulário: índice -> termo
    vocabulario_inv = {i: t for t, i in modelo.tfidf.vocabulary_.items()}

    termos = [
        (
            vocabulario_inv[i],
            float(vec_a[i]),
            float(vec_b[i]),
            float(produto[i]),
        )
        for i in indices_relevantes
        if i in vocabulario_inv
    ]
    termos.sort(key=lambda x: -x[3])
    termos = termos[:top_termos]

    return {
        "score": float(modelo.matriz_similaridade[idx_a, idx_b]),
        "termos_comuns": termos,
    }