import streamlit as st
def init_states():
    if "data" not in st.session_state:
        st.session_state.data = None
