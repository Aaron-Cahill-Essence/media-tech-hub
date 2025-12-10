
import streamlit as st
from utils.G_Sheet_utils import load_g_sheet_tool_display
from utils.G_Sheet_utils import load_integrated_tool_display

st.set_page_config(
    page_title="Search",
    page_icon="media/em_logo.ico",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)

intro_markdown = f"""
            #### Tools for Search
            See here for a collection of tools used for Search Platforms!
            """
st.markdown(intro_markdown, unsafe_allow_html=True)

with st.spinner('Loading Tools for Search!'):
    load_g_sheet_tool_display('Search')
    load_integrated_tool_display()



