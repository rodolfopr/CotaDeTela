# Experimento: escolha de parâmetros TF-IDF

Dataset: filmes_nacionais_enriquecidos.parquet (N=1767 filmes com sinopse válida)
Consulta de referência: "ATÉ QUE A SORTE NOS SEPARE 3"
Top-1 esperado: "ATÉ QUE A SORTE NOS SEPARE 2" (mesma franquia)

| Configuração | ngram_range | min_df | max_df | Score top-1 | Top-1 retornado |
|---|---|---|---|---|---|
| Unigrama (escolhida) | (1,1) | 2 | 0.6 | **0.171** | Sorte nos Separe 2 ✅ |
| Bigrama | (1,2) | 2 | 0.6 | 0.166 | Sorte nos Separe 2 ✅ |
| Bigrama frouxo | (1,2) | 1 | 0.85 | 0.071 | Sorte nos Separe 2 ✅ |

**Decisão:** unigramas com min_df=2 e max_df=0.6, pois:
- Bigramas aumentam vocabulário sem ganho de score (+0.005 de diferença é ruído)
- min_df=1 degrada score em 58% (vocabulário inflado por termos únicos)
- max_df=0.6 filtra termos genéricos sem esvaziar o vocabulário

**Limitação observada:** score de 0.171 para franquia é baixo, pois sinopses
narram histórias diferentes. A similaridade de cosseno sobre TF-IDF captura
sobreposição lexical, não semântica.