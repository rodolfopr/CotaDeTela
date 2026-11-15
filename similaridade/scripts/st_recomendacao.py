import os
import streamlit as st
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Funções para cálculo da similaridade

def calcular_matriz_similaridade(caminho_parquet):
    print("Lendo o arquivo parquet com fastparquet...")
    df = pd.read_parquet(caminho_parquet, engine='fastparquet')
    
    # Remove filmes sem sinopse para evitar erros
    df = df.dropna(subset=['sinopse']).reset_index(drop=True)
    
    # Cria a coluna padronizada de exibição (priorizando o título em português)
    df['titulo_exibicao'] = df['titulo_ptbr'].fillna(df['titulo_original'])
    
    print("Vetorizando as sinopses (TF-IDF)...")
    tfidf = TfidfVectorizer()
    matriz_tfidf = tfidf.fit_transform(df['sinopse'])
    
    print("Calculando a matriz de similaridade de cossenos...")
    matriz_similaridade = cosine_similarity(matriz_tfidf, matriz_tfidf)
    
    return df, matriz_similaridade

def recomendar_filmes(titulo_exibicao, df, matriz_similaridade, top_n=5):
    match = df[df['titulo_exibicao'] == titulo_exibicao]
    
    if match.empty:
        return []
    
    idx = match.index[0]
    scores = list(enumerate(matriz_similaridade[idx]))
    scores = sorted(scores, key=lambda x: x[1], reverse=True)
    scores = scores[1:top_n+1]
    
    filmes_recomendados = []
    for i, score in scores:
        row = df.loc[i]
        filmes_recomendados.append({
            'titulo': row['titulo_exibicao'],
            'sinopse': row['sinopse'],
            'score': score
        })
        
    return filmes_recomendados

def obter_detalhes_filme(titulo_exibicao, df):
    match = df[df['titulo_exibicao'] == titulo_exibicao]
    if match.empty:
        return None
    return match.iloc[0]

# Configuração da página do Streamlit

st.set_page_config(page_title="Recomendador de Filmes Nacionais", layout="centered")

st.title("Sistema de Recomendação de Filmes Nacionais")
st.write("Descubra filmes brasileiros semelhantes com base nas sinopses!")

@st.cache_data
def carregar_dados_com_cache():
    diretorio_atual = os.path.dirname(os.path.abspath(__file__))
    caminho_arquivo = os.path.join(diretorio_atual, "..", "data", "filmes_nacionais_enriquecidos.parquet")
    
    return calcular_matriz_similaridade(caminho_arquivo)

with st.spinner("Carregando base de dados e calculando similaridades..."):
    df_filmes, matriz_sim = carregar_dados_com_cache()

titulos_disponiveis = sorted(df_filmes['titulo_exibicao'].dropna().unique())

# Interface do usuário (Selectbox)
filme_selecionado = st.selectbox(
    "Escolha um filme:",
    options=titulos_disponiveis
)

# Botão para gerar recomendações
if st.button("Recomendar Filmes Similares", type="primary"):
    filme_escolhido = obter_detalhes_filme(filme_selecionado, df_filmes)
    
    if filme_escolhido is not None:
        # Exibe o filme escolhido e sua sinopse
        st.subheader("Filme Selecionado")
        with st.container(border=True):
            st.markdown(f"### **{filme_escolhido['titulo_exibicao']}**")
            sinopse_original = filme_escolhido.get('sinopse')
            if pd.notna(sinopse_original):
                st.write(f"*{sinopse_original}*")
            else:
                st.info("Sinopse não disponível para este filme.")
                
        st.divider()
        
        # Exibir recomendação
        recomendacoes = recomendar_filmes(filme_selecionado, df_filmes, matriz_sim, top_n=5)
        
        st.subheader("Filmes Recomendados (Mais Similares):")
        for i, rec in enumerate(recomendacoes, 1):
            with st.container(border=True):
                st.markdown(f"**{i}. {rec['titulo']}**")
                st.caption(f"Índice de similaridade: {rec['score']:.3f}")
                
                if pd.notna(rec['sinopse']):
                    st.write(f"*{rec['sinopse']}*")
