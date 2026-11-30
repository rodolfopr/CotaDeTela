import logging
from core.data_loader import carregar_dataframe
from core import similarity

df = carregar_dataframe()
titulo = "ATÉ QUE A SORTE NOS SEPARE 3"

configs = {
    "unigrama":     dict(ngram_range=(1, 1), min_df=2, max_df=0.6),
    "bigrama":      dict(ngram_range=(1, 2), min_df=2, max_df=0.6),
    "bigrama_frouxo": dict(ngram_range=(1, 2), min_df=1, max_df=0.85),
}

for nome, overrides in configs.items():
    similarity.PARAMS_TFIDF.update(overrides)
    modelo = similarity.construir_modelo(df)
    print(f"\n=== {nome} ({overrides}) ===")
    for r in similarity.recomendar(titulo, modelo, top_n=5):
        print(f"  {r['score']:.3f} — {r['titulo']}")