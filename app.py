"""Ponto de entrada do app Streamlit Cloud.

Toda a lógica de cálculo vive em core/; toda a lógica de UI vive em ui/.
Este arquivo apenas orquestra: carrega dados, cacheia modelo, monta página.

Fluxo:
  1. Sidebar: busca (topo) + métricas (rodapé).
  2. Main, sem seleção:
       - se termo de busca >= 3 chars -> grade de resultados (paginada)
       - senão                       -> mensagem "use a busca"
  3. Main, com seleção:
       - uma coluna: filme consultado (pôster + sinopse), recomendações abaixo
       - fundo translúcido com a capa do filme consultado
       - botão "Trocar filme" ou mudança no termo de busca limpa a seleção
"""

import nltk
nltk.download("stopwords", quiet=True)

import streamlit as st

from core.data_loader import carregar_dataframe
from core.similarity import construir_modelo, recomendar, detalhes_filme
from ui.cards import (
    aplicar_fundo_poster,
    card_filme_selecionado,
    grade_resultados_busca,
    limpar_fundo,
    lista_recomendacoes,
)
from ui.sidebar import render_sidebar

st.set_page_config(
    page_title="Recomendador de Filmes Nacionais",
    page_icon="🎬",
    layout="wide",
)


@st.cache_data(show_spinner=False)
def carregar_modelo():
    df = carregar_dataframe()
    return construir_modelo(df)


def main():
    st.title("Sistema de Recomendação de Filmes Nacionais")
    st.write("Busque um filme brasileiro para ver seus dados e os similares.")

    with st.spinner("Carregando base e calculando similaridades..."):
        modelo = carregar_modelo()

    # Inicializa estado antes de qualquer leitura
    if "filme_selecionado" not in st.session_state:
        st.session_state["filme_selecionado"] = None
    if "_termo_busca_anterior" not in st.session_state:
        st.session_state["_termo_busca_anterior"] = ""

    # Sidebar: busca + métricas (sempre visível)
    termo_busca = render_sidebar(modelo)

    # Se o termo de busca mudou, limpa a seleção (volta ao Estado 1)
    if termo_busca != st.session_state["_termo_busca_anterior"]:
        st.session_state["filme_selecionado"] = None
        st.session_state["_termo_busca_anterior"] = termo_busca

    titulos = sorted(modelo.df["titulo_exibicao"].dropna().unique())
    filme_selecionado = st.session_state.get("filme_selecionado")

    # --- Estado 1: nenhum filme selecionado ---
    if not filme_selecionado:
        limpar_fundo()
        if len(termo_busca) >= 3:
            grade_resultados_busca(termo_busca, modelo, titulos)
        else:
            st.info("👈 Digite pelo menos 3 caracteres na barra lateral para buscar.")
        return

    # --- Estado 2: filme selecionado ---
    detalhes = detalhes_filme(filme_selecionado, modelo)
    if detalhes is None:
        limpar_fundo()
        st.error("Filme não encontrado na base.")
        if st.button("↩ Trocar filme"):
            st.session_state["filme_selecionado"] = None
            st.rerun()
        return

    recomendacoes = recomendar(filme_selecionado, modelo, top_n=5)
    if not recomendacoes:
        limpar_fundo()
        st.warning("Não foi possível gerar recomendações para este filme.")
        return

    # Fundo translúcido com a capa do filme consultado
    aplicar_fundo_poster(detalhes)

    if st.button("↩ Trocar filme"):
        st.session_state["filme_selecionado"] = None
        st.rerun()

    # --- Filme consultado (pôster à esquerda, sinopse à direita) ---
    st.subheader("Filme consultado")
    card_filme_selecionado(detalhes)

    # --- Recomendações abaixo ---
    st.divider()
    st.subheader("Filmes Recomendados (Mais Similares)")
    lista_recomendacoes(filme_selecionado, recomendacoes, modelo)


if __name__ == "__main__":
    main()