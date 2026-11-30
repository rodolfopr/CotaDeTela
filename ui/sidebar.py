"""Sidebar: busca (topo) + métricas da base (rodapé).

A sidebar NÃO renderiza resultados — apenas o campo de busca. A grade de
resultados vive no main. A seleção do filme é guardada em
st.session_state["filme_selecionado"].
"""

import streamlit as st

def _limpar_selecao():
    st.session_state["filme_selecionado"] = None


def render_sidebar(modelo) -> str:
    with st.sidebar:
        st.header("🔍 Buscar filme")
        termo = st.text_input(
            "Buscar filme",
            placeholder="Digite parte do título...",
            key="termo_busca",
            label_visibility="collapsed",
            on_change=_limpar_selecao,
        )
        st.caption("Digite pelo menos 3 caracteres para ver os filmes.")

        st.divider()

        st.header("📊 Sobre a base")
        st.metric("Filmes com sinopse", len(modelo.df))
        st.metric("Termos no vocabulário", len(modelo.tfidf.vocabulary_))

        with st.expander("Como interpretar a similaridade?"):
            st.write(
                "A similaridade de cosseno varia de 0 a 1. "
                "Valores próximos de 1 indicam sinopses com vocabulário "
                "muito parecido; próximos de 0, sem termos em comum."
            )

    return (termo or "").strip()