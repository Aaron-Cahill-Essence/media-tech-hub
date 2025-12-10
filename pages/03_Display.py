
import streamlit as st
from utils.G_Sheet_utils import load_g_sheet_tool_display
from utils.G_Sheet_utils import load_integrated_tool_display

st.set_page_config(
    page_title="Display",
    page_icon="media/em_logo.ico",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)

intro_markdown = f"""
            #### Tools for Display
            See here for a collection of tools used for Display Platforms!
            """
st.markdown(intro_markdown, unsafe_allow_html=True)

with st.spinner('Loading Tools for Display!'):
    load_g_sheet_tool_display('Display')

    load_integrated_tool_display()