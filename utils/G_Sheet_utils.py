

import gspread
import logging
import pandas as pd
import utils.gcp_utils as gcp_utils
import streamlit as st
from google.oauth2 import service_account
from functools import cache

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

import os
os.environ['GOOGLE_CLOUD_PROJECT'] = 'essence-mt-mfg-clienttools'

def get_g_spread_service_account_secret():
    """Retrieve gspread service account credentials from GCP Secret Manager."""

    credentials = gcp_utils.get_secret(
        secret_name="Media_Tech_Hub_GSpread_Service_Account_Secret",
        as_dict=True
    )
    return credentials

def get_gsheet_client():

    scope = ['https://www.googleapis.com/auth/drive']

    # swapping in new service account:
    creds_dict = get_g_spread_service_account_secret()
    creds = service_account.Credentials.from_service_account_info(creds_dict, scopes=scope)
    client = gspread.authorize(creds)
    return client


def get_dataframe(spreadsheet_name, tab):
    client = get_gsheet_client()
    # worksheet = client.open('Version 2: Chromebooks Amazon Pacing doc Q1 2023 - SEM & DSP').worksheet(str(tab))

    worksheet = client.open(spreadsheet_name)
    sheet = worksheet.worksheet(tab)
    values = sheet.get_all_values()
    headers = values.pop(0)
    df = pd.DataFrame(values, columns=headers)
    df.loc[len(df)] = [None] * len(df.columns)
    return df

def tool_info(df) -> str:
    text = []

    for row in range(len(df)):
        tool_name = df['Tool'][row]
        description = df['Description'][row]
        user_guide = df['User Guide'][row]
        link = df['Link'][row]
        #platform = df['Platform'][row]

        if user_guide=='NA':
            user_guide_row = f'Please navigate to the tool for access to the relevant <a href="{link}">user guide</a><span style="font-size: 12px;"></span>.'
        else:
            user_guide_row = f'Please click here for access to the <a href="{user_guide}" target="_self">user guide</a>'

        text_per_row = f"""

                    #### <a href="{link}">{tool_name}</a><span style="font-size: 42px;"></span> 

                    {description} <br> {user_guide_row}
                    """
        text.append(text_per_row)

    return '\n\n'.join(text)

#@cache
#@st_spinner("Preparing CSV file...")
@st.cache_data(show_spinner=False)
def load_g_sheet_tool_display(discipline:str):
    spreadsheet_name = 'MT | MFG & X-Client | Central Document | Tool List, Prioritization Framework, Roadmap, Contacts'
    tab = 'Streamlit_Media_Tech_Hub_Tools'
    df = get_dataframe(spreadsheet_name, tab)

    required_df = df[df['Discipline'] == discipline]
    required_df = required_df.reset_index()
    text = tool_info(required_df)

    markdown = f"""   
        {text}
    """

    st.markdown(markdown, unsafe_allow_html=True)

def load_integrated_tool_display():
    # In built Streamlit Tools

    markdown = """
           #### <a href="/Integrated_Tools" target="_self">RSA asset combinations</a>

           Part of ASAP Auditor creative reporting, this real-time report lists the
           impressions served per asset combinations across responsive search ads for a
           given Google Ads account and time period. <br> Please click here for access to the <a href="User_guide" target="_self">user guide</a>.

            #### <a href="/Integrated_Tools" target="_self">mini BPFL</a> 
                
            A set of experimental safety checks based on real-time account data covering
            Google Ads campaigns, ad groups and ads. <br> Please click <a href='User_guide' target='_self'>here</a> for access to the user guide
         
             #### <a href="/Integrated_Tools" target="_self">Amazon Email Automation</a> 
                
            A tool to send and schedule Amazon reports <br> Please click <a href='User_guide' target='_self'>here</a> for access to the user guide
            
           """

    st.markdown(markdown, unsafe_allow_html=True)
