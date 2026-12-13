import streamlit as st
from agent import responder

st.set_page_config(page_title="Portfólio GraphRAG — Bernardo Enock", page_icon="🧠")
st.title("🧠 Portfólio GraphRAG")
st.caption("Pergunte qualquer coisa sobre a trajetória profissional do Bernardo Enock. As respostas são baseadas no grafo Neo4j e citam a fonte.")

# Inicializa o histórico
if "messages" not in st.session_state:
    st.session_state.messages = []

# Exibe mensagens anteriores
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("citacoes_validas") is not None:
            st.caption(f"✅ Citações validadas" if msg["citacoes_validas"] else "⚠️ Resposta sem evidência no grafo")

# Input do usuário
if pergunta := st.chat_input("Ex.: Quais projetos usam Neo4j?"):
    # Adiciona mensagem do usuário
    st.session_state.messages.append({"role": "user", "content": pergunta})
    with st.chat_message("user"):
        st.markdown(pergunta)

    # Chama o agente
    with st.chat_message("assistant"):
        with st.spinner("Consultando o grafo..."):
            try:
                resultado = responder(pergunta)
                st.markdown(resultado["resposta"])
                if resultado["citacoes_validas"]:
                    st.caption("✅ Citações validadas no grafo.")
                else:
                    st.caption("⚠️ Esta resposta não pôde ser validada no grafo.")
                # Opcional: expandir para mostrar o contexto usado
                with st.expander("Ver evidências recuperadas"):
                    st.code(resultado["contexto_usado"])
            except Exception as e:
                st.error(f"Erro ao consultar o grafo: {e}")
                resultado = {"resposta": "Erro interno.", "citacoes_validas": False}

    # Salva no histórico
    st.session_state.messages.append({
        "role": "assistant",
        "content": resultado["resposta"],
        "citacoes_validas": resultado["citacoes_validas"]
    })