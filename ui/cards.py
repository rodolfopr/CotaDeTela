"""Componentes de UI para exibição de filmes e recomendações."""

import pandas as pd
import streamlit as st


# ============================================================
# Helpers
# ============================================================

def _poster_valido(poster) -> bool:
    return isinstance(poster, str) and poster.strip() != ""


def _poster_placeholder() -> None:
    st.markdown(
        "<div style='height:260px;background:#222;border-radius:8px;"
        "display:flex;align-items:center;justify-content:center;"
        "color:#666;font-size:0.85rem;'>Sem pôster</div>",
        unsafe_allow_html=True,
    )


# ============================================================
# Card do filme consultado (vertical)
# ============================================================

def card_filme_selecionado(detalhes: dict) -> None:
    """Card horizontal: pôster à esquerda, título + sinopse à direita."""
    with st.container(border=True):
        col_img, col_txt = st.columns([1, 3])
        with col_img:
            poster = detalhes.get("poster_url")
            if _poster_valido(poster):
                st.image(poster, use_container_width=True)
            else:
                _poster_placeholder()
        with col_txt:
            st.markdown(f"### **{detalhes['titulo_exibicao']}**")
            sinopse = detalhes.get("sinopse")
            if pd.notna(sinopse) and sinopse:
                st.write(f"*{sinopse}*")
            else:
                st.info("Sinopse não disponível para este filme.")


def aplicar_fundo_poster(detalhes: dict) -> None:
    """Injeta CSS com a capa do filme como fundo translúcido do main."""
    poster = detalhes.get("poster_url")
    if not _poster_valido(poster):
        return

    st.markdown(
        f"""
        <style>
        /* Fundo translúcido com a capa do filme consultado */
        [data-testid="stAppViewContainer"] {{
            background-image:
                linear-gradient(rgba(20, 20, 20, 0.85), rgba(20, 20, 20, 0.92)),
                url("{poster}");
            background-size: cover;
            background-position: center top;
            background-attachment: fixed;
            background-repeat: no-repeat;
        }}
        /* Mantém a sidebar com fundo sólido, sem interferência */
        [data-testid="stSidebar"] {{
            background-color: rgba(20, 20, 20, 0.95) !important;
        }}
        /* Deixa o conteúdo principal legível sobre o fundo */
        [data-testid="stAppViewContainer"] .main .block-container {{
            background-color: rgba(20, 20, 20, 0.55);
            border-radius: 12px;
            padding: 2rem;
            backdrop-filter: blur(2px);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def limpar_fundo() -> None:
    """Remove o fundo translúcido (chamado quando não há filme selecionado)."""
    st.markdown(
        """
        <style>
        [data-testid="stAppViewContainer"] {
            background-image: none;
        }
        [data-testid="stAppViewContainer"] .main .block-container {
            background-color: transparent;
            backdrop-filter: none;
            padding: 1rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ============================================================
# Seletor: busca + grade de pôsteres clicáveis
# ============================================================

def seletor_filme(
    modelo,
    titulos: list[str],
    chave: str = "filme_selecionado",
    limite: int = 12,
) -> str | None:
    """Campo de busca + grade de pôsteres clicáveis.

    A seleção é guardada em st.session_state[chave]. Retorna o título
    selecionado ou None se nada foi escolhido ainda.
    """
    if chave not in st.session_state:
        st.session_state[chave] = None

    # Já tem seleção? Mostra resumo + botão para trocar, e retorna.
    if st.session_state[chave]:
        st.success(f"Filme selecionado: **{st.session_state[chave]}**")
        if st.button("↩ Trocar filme", key=f"{chave}_trocar"):
            st.session_state[chave] = None
            st.rerun()
        return st.session_state[chave]

    # Sem seleção: campo de busca
    termo = st.text_input(
        "Buscar filme",
        placeholder="Digite parte do título (mínimo 3 caracteres)...",
        key=f"{chave}_busca",
    )

    termo_limpo = (termo or "").strip()
    if len(termo_limpo) < 3:
        st.caption("Digite pelo menos 3 caracteres para ver os filmes.")
        return None

    termo_lower = termo_limpo.lower()
    filtrados = [t for t in titulos if termo_lower in t.lower()]

    if not filtrados:
        st.warning("Nenhum filme encontrado com esse termo.")
        return None

    if len(filtrados) > limite:
        st.caption(f"{len(filtrados)} resultados. Mostrando os {limite} primeiros.")
        filtrados = filtrados[:limite]
    else:
        st.caption(f"{len(filtrados)} resultado(s).")

    # Grade de cards clicáveis
    n_cols = 4
    for i in range(0, len(filtrados), n_cols):
        cols = st.columns(n_cols, gap="small")
        for col, titulo in zip(cols, filtrados[i:i + n_cols]):
            with col:
                _card_clicavel(titulo, modelo, chave)

    return st.session_state.get(chave)


def _card_clicavel(titulo: str, modelo, chave: str) -> None:
    """Card individual da grade: pôster + título + botão de selecionar."""
    row = modelo.df[modelo.df["titulo_exibicao"] == titulo].iloc[0]
    poster = row.get("poster_url")

    with st.container(border=True):
        if _poster_valido(poster):
            st.image(poster, use_container_width=True)
        else:
            _poster_placeholder()

        st.caption(f"**{titulo}**")

        if st.button(
            "Selecionar",
            key=f"{chave}_btn_{titulo}",
            use_container_width=True,
        ):
            st.session_state[chave] = titulo
            st.rerun()


# ============================================================
# Lista de recomendações com explicação ao lado
# ============================================================

def _card_recomendacao(
    rank: int,
    rec: dict,
    filme_consultado: str,
    modelo,
) -> None:
    """Uma linha: pôster | título + sinopse | explicação dos termos."""
    from core.similarity import explicar_similaridade

    col_poster, col_info, col_explicacao = st.columns([1, 2, 2])

    with col_poster:
        if _poster_valido(rec.get("poster_url")):
            st.image(rec["poster_url"], use_container_width=True)
        else:
            _poster_placeholder()

    with col_info:
        st.markdown(f"### {rank}. {rec['titulo']}")
        st.caption(f"Similaridade de cosseno: {rec['score']:.1%}")
        sinopse = rec.get("sinopse")
        if sinopse:
            st.write(f"*{sinopse}*")
        else:
            st.caption("Sinopse não disponível.")

    with col_explicacao:
        st.markdown("**Por que foi recomendado:**")
        try:
            explicacao = explicar_similaridade(
                filme_consultado, rec["titulo"], modelo, top_termos=8
            )
        except ValueError:
            st.caption("Explicação indisponível.")
            return

        termos_relevantes = [
            t for t in explicacao["termos_comuns"] if t[3] > 0.01
        ]
        if not termos_relevantes:
            st.caption("Nenhum termo significativo em comum.")
            return

        for termo, wa, wb, contrib in termos_relevantes:
            st.markdown(
                f"- `{termo}` "
                f"<span style='color:#888;font-size:0.85em;'>"
                f"(consultado {wa:.2f} · recomendado {wb:.2f} · "
                f"contrib. {contrib:.3f})</span>",
                unsafe_allow_html=True,
            )


def lista_recomendacoes(
    filme_consultado: str,
    recomendacoes: list[dict],
    modelo,
) -> None:
    """Lista vertical: pôster, sinopse e explicação lado a lado."""
    for i, rec in enumerate(recomendacoes, 1):
        with st.container(border=True):
            _card_recomendacao(i, rec, filme_consultado, modelo)

def grade_resultados_busca(
    termo: str,
    modelo,
    titulos: list[str],
    chave: str = "filme_selecionado",
    por_pagina: int = 12,
) -> None:
    """Grade paginada de pôsteres clicáveis, filtrada pelo termo de busca."""
    termo_limpo = (termo or "").strip()
    if len(termo_limpo) < 3:
        return

    termo_lower = termo_limpo.lower()
    filtrados = [t for t in titulos if termo_lower in t.lower()]

    if not filtrados:
        st.warning("Nenhum filme encontrado com esse termo.")
        return

    total = len(filtrados)
    total_paginas = max(1, (total + por_pagina - 1) // por_pagina)

    # Chave de página depende do termo — se o termo muda, a página reseta
    chave_pagina = f"_pagina_busca_{termo_lower}"
    if chave_pagina not in st.session_state:
        st.session_state[chave_pagina] = 1

    # Garante que a página está no intervalo válido
    pagina_atual = st.session_state[chave_pagina]
    if pagina_atual > total_paginas:
        pagina_atual = total_paginas
        st.session_state[chave_pagina] = pagina_atual
    if pagina_atual < 1:
        pagina_atual = 1
        st.session_state[chave_pagina] = pagina_atual

    inicio = (pagina_atual - 1) * por_pagina
    fim = inicio + por_pagina
    pagina = filtrados[inicio:fim]

    st.caption(
        f"{total} resultado(s) — página {pagina_atual} de {total_paginas}"
    )

    # Grade 4 colunas
    n_cols = 4
    for i in range(0, len(pagina), n_cols):
        cols = st.columns(n_cols, gap="small")
        for col, titulo in zip(cols, pagina[i:i + n_cols]):
            with col:
                _card_clicavel(titulo, modelo, chave)

    # Navegação
    if total_paginas > 1:
        col_ant, col_meio, col_prox = st.columns([1, 2, 1])
        with col_ant:
            if st.button(
                "← Anterior",
                disabled=(pagina_atual == 1),
                use_container_width=True,
                key=f"{chave_pagina}_ant",
            ):
                st.session_state[chave_pagina] -= 1
                st.rerun()
        with col_prox:
            if st.button(
                "Próxima →",
                disabled=(pagina_atual == total_paginas),
                use_container_width=True,
                key=f"{chave_pagina}_prox",
            ):
                st.session_state[chave_pagina] += 1
                st.rerun()