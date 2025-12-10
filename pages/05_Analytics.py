import streamlit as st
from utils.G_Sheet_utils import load_g_sheet_tool_display

st.set_page_config(
    page_title="Analytics",
    page_icon="media/em_logo.ico",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)

intro_markdown = f"""
            #### Tools for Analytics
            See here for a collection of tools used for Analytics!
            """
st.markdown(intro_markdown, unsafe_allow_html=True)

with st.spinner('Loading Tools for Analytics!'):
    load_g_sheet_tool_display('Analytics')