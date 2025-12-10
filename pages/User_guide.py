
import streamlit as st
from utils.streamlit_utils import update_session_state

USER_GUIDES = {}

st.set_page_config(
    page_title="User guide",
    page_icon="media/em_logo.ico",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)
update_session_state()


def guide(name):
    """Decorator to register the decorated function as a user guide with a
    unique name."""

    def decorator_guide(func):
        USER_GUIDES[name] = func
        return func

    return decorator_guide



@guide("MFG Media Tech Hub")
def mfg_media_tech_hub():
    st.markdown("""
        MFG Media Tech Hub is a collection of automated tools developed by Essence's Media Technology team for various MFG teams globally.

        #### User guides

        Pick a tool-specifc user guide from the drop-down list on the right:

        """)

    st.image("media/user_guide_dropdown.png")

    st.markdown("""

        #### Truncated Google Sheet exports

        Several tools support exporting their results to Google Sheets, which has a 10 million total document cell limit. Reports which would cross this threshold will display the following error message instead of their data: *This report would increase the document's total cell count to xx,xxx,xxx but only 10,000,000 cells can be written to a single Google Sheet document*.

        As a workaround for large reports, try pulling and exporting your data in multiple smaller chunks using smaller date ranges and filters if possible, and/or exporting your data as CSV which doesn't have a cell limit.

        """)

@guide("Amazon Reporting Automation")
def mfg_media_tech_hub():
    st.markdown("""
            This tool allows you to send Amazon reports (either single, or grouped together) to any given spreadsheet. You can also set these reports for particular daily schedules.  
        
            The data pipeline is as follows:
            
            Pre-scheduled Amazon report (which you set up within the Amazon platform) → Gmail inbox (aaron.cahill@mediafutures.com) → Spreadsheet of user.
            
            """)

    st.markdown("""
            
            #### Please follow these steps before proceeding with the tool:
            1. Navigate to Amazon Ads Platform
            2. Select 'Measurement and Reporting'
            3. Select 'Create Report'. You should see the following:
            
            """)

    st.image("media/Amazon_Report.png")

    st.markdown("""
            4. Schedule the report, to the specific email of Aaron.cahill@mediafuturesgroup.com
            
    """)

    #st.image("media/Amazon_Report_image_two.png")

    st.markdown("""

                #### Proceed with these steps to use the tool:
                1. Click 'Create new report', and fill in the required details.
                """)

    #st.image("media/Amazon_Report_image_three.png")

    st.info("""Note: The value entered into the *Email Subject Line* box should be the same as what you named the report within the Amazon platform""", icon="ℹ️")

    st.markdown("""
                2. Click 'Confirm Creation of Report'
                3. Click 'Retrieve Reports'
                4. Click on the report within the dropdown menu
                5. Select your given report
                6. Click 'Run Report'
    """)
    st.image("media/Amazon_retrieve_run_report.png")

@guide("RSA asset combinations report")
def rsa_asset_combinations():
    st.markdown("""
        Part of [ASAP Auditor](https://datastudio.google.com/u/0/reporting/5c6da703-6c0b-46ac-980f-5cb910c445b4) creative reporting, this real-time report lists the impressions served per asset combinations across responsive search ads for a given Google Ads account and time period.

        This is the same information you could access manually via the following part of the Google Ads UI:

        """)

    st.image("media/rsa_asset_combination.png")

    st.markdown("""
        #### How to use

        1) Select a Google Ads account, time period and any optional filters
        2) Click *Run report*
        3) The tool outputs two reports:
            - `all_asset_combinations` shows asset combinations served by specific ads, sorted by *impressions* column in descending order where *impressions* is the total number of impressions a given asset combination has served for a specific ad for the selected time period.
            - `unique_asset_combinations` shows a **unique** asset combinations per row, sorted by *impressions* column in descending order where *impressions* is the total number of impressions a given asset combination has served across all ads for the selected time period - the *ad_count* column shows the number of ads a given asset combination was serving for.

        """)

    st.info("""Large reports might take up to minutes to run and even longer to
        export to a GSheet - try using a smaller date range or any of the
        optional filters for faster results. Exporting to CSV is also generally
        much faster for large results.""", icon="ℹ️")


@guide("mini BPFL")
def mini_bplf():
    st.markdown("""A set of experimental safety checks based on real-time
        account data covering Google Ads campaigns, ad groups and ads. New
        checks are constantly added, kepp an eye out for the :new: sign to spot
        them.""")

    st.info("""There are many included checks, some are more relevant to your pod
        than others. It's up to you to decide which checks to run and how to
        action specific violations in the context of your specific
        team.""", icon="ℹ️")

    st.markdown("""

        #### How to use

        1) Select a Google Ads account and at least one campaign/ad group/ad level check
        2) Click *Run report*
        3) The tool outputs a `flags` report listing all campaigns/ad groups/ads violating your selected checks, with a *flag_comment* column providing additional context for each flag

        #### What is being checked

        mini BPFL only checks campaigns/ad groups/ads that are serving when the
        tool is running:
        - Campaign level checks only run on enabled campaigns that have not ended
        - Ad group level checks only run on enabled ad groups, that are under enabled campaigns that have not ended
        - Ad level checks only run on enabled ads, that are under enabled ad groups and enabled campaigns that have not ended

        """)

guide = st.sidebar.selectbox(
    label='Select user guide',
    options=USER_GUIDES.keys()
)
st.title(f"{guide} user guide")
USER_GUIDES[guide]()

