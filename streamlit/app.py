"""MPSA - Application de Détection de Fraude"""

import streamlit as st
from fraud import description_type_transaction
from analyse import affichage
from stats import dataset
from statx import init_states
from config import CUSTOM_CSS

st.set_page_config(page_title="MPSA - Détection de Fraude", page_icon="💳", layout="wide")
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

init_states()

if st.session_state.data is None:
    with st.spinner("Chargement des données..."):
        st.session_state.data = dataset()

data = st.session_state.data

# Header
st.markdown("""
<div class="main-header">
    <h1>💳 MPSA – Détection de Fraude</h1>
    <p>Système intelligent d'analyse des transactions</p>
</div>
""", unsafe_allow_html=True)

if data is None:
    st.error("❌ Impossible de charger les données.")
    st.stop()

# Sidebar navigation
with st.sidebar:
    st.markdown('<h2 style="color:#00B4D8; text-align:center;">🔐 MPSA</h2>', unsafe_allow_html=True)
    st.markdown("---")
    nav = st.radio("Navigation", ["📊 Analyse Simple", "🔍 Analyse Approfondie"], label_visibility="collapsed")

# Content
if "Simple" in nav:
    st.markdown('<h2 class="section-title">👥 Analyse des Clients</h2>', unsafe_allow_html=True)
    description_type_transaction(data)
else:
    st.markdown('<h2 class="section-title" style="color:#EF476F;">🔍 analyse sur les transactions </h2>', unsafe_allow_html=True)
    affichage(data)