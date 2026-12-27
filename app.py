"""Interface Streamlit para a triagem de tickets."""

import streamlit as st

from triagem import MODELO, MODO, TriagemRecusada, estimar_custo, triar

EXEMPLOS = {
    "Loja parada (PT)": "Boa noite, meu cardápio sumiu do link e os clientes não conseguem pedir, é sexta à noite!!",
    "Impressora (ES)": "Hola, la impresora no imprime los pedidos automáticamente desde ayer. ¿Qué hago?",
    "Dúvida de uso (PT)": "Oi! Como faço para colocar um adicional de bacon no hambúrguer?",
    "Cobrança (PT)": "Fui cobrado duas vezes no cartão esse mês pelo plano. Quero meu dinheiro de volta.",
}

CORES_URGENCIA = {"baixa": "green", "media": "blue", "alta": "orange", "critica": "red"}

st.set_page_config(page_title="Triagem de Tickets", page_icon="🎫")
st.title("🎫 Triagem de tickets com Amazon Bedrock")
st.caption(f"Modelo: `{MODELO}`")
if MODO == "simulado":
    st.info("**Modo simulado**: respostas geradas por regras locais, sem chamar a AWS (custo zero). "
            "Para usar o Bedrock de verdade, defina `MODO=bedrock` no `.env`.")

exemplo = st.selectbox("Carregar exemplo", ["(nenhum)", *EXEMPLOS])
texto_inicial = EXEMPLOS.get(exemplo, "")
mensagem = st.text_area("Mensagem do cliente", value=texto_inicial, height=150)

if st.button("Triar", type="primary", disabled=not mensagem.strip()):
    with st.spinner("Consultando o Bedrock..."):
        try:
            triagem, uso = triar(mensagem)
        except TriagemRecusada as erro:
            st.warning(str(erro))
            st.stop()
        except Exception as erro:  # credenciais, região, acesso ao modelo
            st.error(f"Falha ao chamar o Bedrock: {erro}")
            st.stop()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Tema", triagem.tema)
    col2.markdown(f"**Urgência**  \n:{CORES_URGENCIA[triagem.urgencia]}[{triagem.urgencia.upper()}]")
    col3.metric("Idioma", triagem.idioma)
    col4.metric("Sentimento", triagem.sentimento)

    st.subheader("Resumo")
    st.write(triagem.resumo)
    st.subheader("Rascunho de resposta")
    st.text_area("Copie e ajuste", triagem.rascunho_resposta, height=120)
    st.subheader("Próximo passo (interno)")
    st.info(triagem.proximo_passo)

    custo = estimar_custo(uso)
    rotulo = "custaria" if MODO == "simulado" else "custou"
    if custo is not None:
        st.caption(f"Tokens: {uso['entrada']} entrada / {uso['saida']} saída · "
                   f"no Bedrock isso {rotulo} ~US$ {custo:.4f} (estimativa)")

    with st.expander("JSON"):
        st.json(triagem.model_dump())
