"""pagina inicial do sistema

rodar com streamlit run src/app.py
cada arquivo da pasta src/pages vira uma aba no menu lateral
"""
import streamlit as st

st.set_page_config(page_title="Administração de Condomínios", layout="wide")
st.title("Sistema de Administração de Condomínios")
st.write("Use o menu lateral para acessar as telas do sistema.")