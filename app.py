"""Página do Filtro de Portfólio de Inovação. Para abrir: streamlit run app.py

Só o botão "Classificar" chama a IA. O desenho e o balanço usam o resultado guardado.
"""

import os

import streamlit as st

import classificar as cl
import diamante


def carregar_chave():
    """Usa a chave do .env; se não houver, tenta o st.secrets."""
    if not cl.tem_chave():
        try:
            os.environ["ANTHROPIC_API_KEY"] = st.secrets["ANTHROPIC_API_KEY"]
        except (KeyError, FileNotFoundError):
            pass  # sem chave em nenhum dos dois: classificar() avisa com mensagem clara


st.set_page_config(page_title="Duplo Diamante", layout="wide")
st.title("Filtro de Portfólio de Inovação")
st.write("Cole as iniciativas, uma por linha. A IA indica em que estágio do Duplo Diamante cada uma está.")
texto = st.text_area("Iniciativas", "\n".join(cl.EXEMPLO), height=220)
iniciativas = cl.separar_linhas(texto)

if st.button("Classificar", type="primary"):
    carregar_chave()
    try:
        with st.spinner("Classificando as iniciativas..."):
            st.session_state["itens"] = cl.classificar(iniciativas)
    except cl.ErroClassificacao as erro:
        st.error(str(erro))

itens = st.session_state.get("itens")
if itens:
    if [c["iniciativa"] for c in itens] != iniciativas:
        st.info("O desenho abaixo é da última classificação. A lista mudou: clique em Classificar para atualizar.")
    # st.iframe substitui st.components.v1.html, que o Streamlit marcou para remoção.
    st.iframe(diamante.desenhar(itens), height="content", alt="Duplo diamante com as iniciativas por estágio")
    st.subheader("Balanço do portfólio")
    st.write(" ".join(diamante.ler_balanco(itens)))
