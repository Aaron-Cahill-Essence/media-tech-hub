
import streamlit as st
import pandas as pd
import streamlit as st
import utils.streamlit_utils as st_utils
import utils.google_ads_utils.loaders as ga_loaders
from utils.streamlit_utils import update_session_state, get_iap_email
#from utils.streamlit_utils import log_tool_tracker

#Oauth imports
from google_auth_oauthlib.flow import Flow
import streamlit as st
import os
import json
# import secret
import os
from utils.gcp_utils import get_secret, return_auth_code_from_url, new_share_serv_account_sheet, set_button_state, \
    access_token_from_auth_code

TOOLS = {}

st.set_page_config(
    page_title="Integrated Tools",
    page_icon="media/em_logo.ico",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)
update_session_state()


#Tool tracker functions
#Tool tracker imports
import os
import re
import sys
import json
from streamlit.web.server.websocket_headers import _get_websocket_headers

def get_iap_email():
    headers = _get_websocket_headers()  # Requires streamlit >= 1.14.0
    iap_header = headers.get("X-Goog-Authenticated-User-Email", "")
    if match := re.match(r"accounts.google.com:(.+)", iap_header):
        return match.group(1)
    elif user_email := os.environ.get("IAP_USER_EMAIL"):
        return user_email
    raise ValueError("The user's email address cannot be determined")


def integrated_tool(name):
    """Decorator to register the decorated function as an integrated tool with a
    unique name."""
    def decorator_integrated_tool(func):
        TOOLS[name] = func
        return func
    return decorator_integrated_tool

#Tool Executed
#event = "Tool Executed"
#_EM_TOOL_TRACKER_TOOL_ID = "RSA Asset Combinations"
#custom_params = {"Tool": "RSA Asset Combinations", "Environment": "[picking up environment variable]"}


@integrated_tool("Amazon Reporting Automation")
def amazon_email_automation():
    import streamlit as st
    app_env = os.environ.get("APP_ENV")
    #custom_params = {"environment": str(app_env)}
    #log_tool_tracker("amazon_email_automation", "Amazon_tool_page_opened", {"environment": app_env})

    from utils.Amazon_Helper_Tools import handle_create_new_report_input, retrieve_and_display_reports, selected_report, \
        show_additional_buttons, \
        handle_run_report, initialize_session_state, get_filtered_df, handle_delete_report, handle_edit_report, \
        get_cloud_scheduler_job_details, safe_int, populate_boxes_using_sched, confirm_creation_of_report, \
        handle_schedule_report

    from utils.Streamlit_Helper_Tools import retrieve_all_reports, run_report, delete_report
    from utils.Streamlit_Helper_Tools import send_firestore_data, get_secret, convert_list_to_string


    report = None

    initialize_session_state([
        'retrieve_reports',
        'create_new_report',
        'show_reports',
        'show_run_report_button',
        'stored_reports_df',
        'show_edit_button',
        'reveal_values',
        'stored_reports_df',
        'retrieve_reports',
        'all_reports',
        'report_edited', 'show_delete_button', 'show_schedule_button', 'schedule_report', 'sheet_share'
    ])

    #os.environ["GOOGLE_CLOUD_PROJECT"] = 'essence-mt-mfg-clienttools'

    app_env = os.environ.get("APP_ENV")
    global redirect_uri
    if app_env == 'local':
        #user = 'new_user_41'
        #user = 'new_user_43'
        user = 'Aaroncahill@mediafuturesgroup.com'

    elif app_env == 'staging':
        user = get_iap_email()
    elif app_env == 'production':
        user = get_iap_email()

    #Intro
    markdown = """
                This tool sends (or can be scheduled to send) Amazon reports to a spreadsheet. You must first set up these reports within the Amazon platform. 
                Please check out the
                <a href="User_guide" target="_blank">user guide</a> for detailed
                instructions.

                """
    st.markdown(markdown, unsafe_allow_html=True)

    ##Create reports
    if st.button("Create new report"):
        st.session_state['create_new_report'] = True
        # st.session_state['retrieve_reports'] = False  # Close the 'Retrieve reports' section

    if st.session_state['create_new_report']:
        report_data = handle_create_new_report_input()
        if st.button('Confirm Creation of Report'):
            confirm_creation_of_report(report_data, user)

    ## Retrieve all reports
    if st.button("Retrieve reports"):
        st.session_state.retrieve_reports = True

    # st.write('here is retrieve_reports state')
    # st.write(st.session_state.retrieve_reports)
    # Retrieve single report
    if st.session_state.retrieve_reports:
        if st.session_state.all_reports is None or st.session_state.all_reports is False:
            try:
                st.session_state.all_reports = retrieve_all_reports(user)
            except:
                st.write('You must create a report in order to proceed')


        # st.write('check if report is empty')
        # st.write(st.session_state.all_reports)
        if st.session_state.all_reports is None:
            st.error('Please create a report in order to proceed!')

        else:
            #st.write('now defining report')
            try:
                report = selected_report(st.session_state.all_reports, widget_key='orig_report_key')

                # st.write(len(report))
                # to show updated values
                report_placeholder = st.empty()
                report_placeholder.write(report)

                # st.write(len(report))
                if len(report) == 1:
                    st.session_state.show_edit_button = True
                    st.session_state.show_delete_button = True
                    st.session_state.show_run_report_button = True
                    st.session_state.show_schedule_button = True

                if len(report) > 1:
                    st.session_state.show_edit_button = False
                    st.session_state.Edit_report = False
                    st.session_state.show_delete_button = False
            except:
                st.error('You must create a report to proceed')
    # Run report
    # st.write(st.session_state['show_run_report_button'])

    if st.session_state['show_run_report_button'] and 'report' in locals() and report is not None:
        handle_run_report(report)

        #log_tool_tracker("amazon_email_automation", "Tool Executed",
         #                {"environment": app_env})

        #log_map("amazon_email_automation", "Report Executed", custom_params=None)
        #st.write('The Tool tracker has been executed')

        # Edit report

    if st.session_state['show_edit_button'] and 'report' in locals() and report is not None:
        # st.write('here is report')
        # st.write(report)
        edited_data = handle_edit_report(user, report)
        # st.write(f'the text of edited_data: {edited_data}')

        if edited_data is not None:
            new_report_name = edited_data['Report_Name']
            updated_firestore = send_firestore_data(new_report_name, edited_data, user)

            # present updated report
            report_name = report['Report_Name'].iloc[
                0]  ##not sure if this is only getting the first of al my reports...
            report = get_filtered_df(report_name, user)
            report_placeholder.write(report)

            # update full report
            st.session_state.all_reports = retrieve_all_reports(user)
            st.success(f"{report_name} has been edited!")

    if st.session_state['show_delete_button'] and 'report' in locals() and report is not None:
        # Delete report
        deleted_data = handle_delete_report(user, report)
        # st.write(f'the text of deleted data: {deleted_data}')

        if deleted_data is not None:
            # update full report
            st.session_state.all_reports = retrieve_all_reports(user)
            st.success('Report has been deleted')

    if st.session_state['show_schedule_button'] and 'report' in locals() and report is not None:

        if st.button('Create or Edit Schedule'):
            st.session_state.schedule_report = True

        if st.session_state.schedule_report:
            report_name = report['Report_Name'].tolist()[0]
            # st.write(report_name)

            spreadsheet_url = report['Spreadsheet_Url'].tolist()[0]
            subject_lines = report['Email_Subject_Line'].tolist()[0]
            target_tab = report['Tab'].tolist()[0]
            group_by_campaign = report['Group_By_Campaign'].tolist()[0]

            # Set your project, location, and service account information
            # Set your project, location, and service account information
            project_id = "essence-mt-mfg-clienttools"
            location_id = "europe-west2"  # e.g. "us-central1"
            # service_account_email = "amazon-cloud-function-trigger@essence-mt-mfg-clienttools.iam.gserviceaccount.com"

            new_scheduled_data = handle_schedule_report(user, report)
            # st.write(f'the text of new_scheduled_data: {new_scheduled_data}')

            if new_scheduled_data is not None:
                new_report_name = new_scheduled_data['Report_Name']
                # st.success(f"{new_report_name} has been updated!")
                # updated_firestore = send_firestore_data(new_report_name, new_scheduled_data, user)

                # present updated report
                # report_name = new_scheduled_data['Report_Name'].iloc[0]  ##not sure if this is only getting the first of al my reports...
                report = get_filtered_df(new_report_name, user)
                report_placeholder.write(report)

                # update full report
                st.session_state.all_reports = retrieve_all_reports(user)
                st.success(f"This schedule of {new_report_name} has been updated!")

    #Adding in Credentials component

    #os.environ["GOOGLE_CLOUD_PROJECT"] = 'essence-mt-mfg-clienttools'

    app_env = os.environ.get("APP_ENV")
    global redirect_uri
    if app_env == 'local':
        redirect_uri = 'http://localhost:8080'
        #redirect_uri = "https://staging-dot-essence-mt-mfg-clienttools.nw.r.appspot.com/Integrated_Tools"
    elif app_env == 'staging':
        redirect_uri = "https://staging-dot-essence-mt-mfg-clienttools.nw.r.appspot.com/Integrated_Tools"
    elif app_env == 'production':
        redirect_uri = "https://production-dot-essence-mt-mfg-clienttools.nw.r.appspot.com/Integrated_Tools"

    buttons = ['share_sheet']
    for button in buttons:
        set_button_state(button)

    #st.write(f'session state 0: {st.session_state}')

    if st.button('Authorise'):
        st.session_state.sheet_share = True

        #st.write('starting authorization process')
        secret_content = get_secret(
            secret_name="Amazon_email_automation_OAuth_client_id",
            as_dict=False)
        secrets_dict = json.loads(secret_content)
        client_config = {
            'web': secrets_dict['web']
        }
        flow = Flow.from_client_config(
            client_config,
            scopes=["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"],
            redirect_uri=redirect_uri
        )

        authorization_url, state_code = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true')

        st.write(f'''<h6>
            Please login using this <a target="_self"
            href="{authorization_url}">url</a></h1>''',
                 unsafe_allow_html=True)

        from urllib.parse import urlparse, parse_qs
        parsed_url = urlparse(authorization_url)
        params = parse_qs(parsed_url.query)

    authorization_code = return_auth_code_from_url()

    # Acquire Access token & Refresh token
    if authorization_code is not None:
        st.success("Authorisation successful!")
        #st.write('Now presenting second button - two:')
        client_id_secret = get_secret('Amazon_email_automation_gsheet_token_acquisition', as_dict=True)
        CLIENT_ID = client_id_secret['client_id']
        CLIENT_SECRET = client_id_secret['client_secret']
        REDIRECT_URI = redirect_uri
        access_token = access_token_from_auth_code(CLIENT_ID, CLIENT_SECRET, REDIRECT_URI, authorization_code)

        #st.write(f"Here is the access token retrieved: {access_token}")
        if not st.session_state.get('access_token', None):
            # access_token = response.json().get('access_token')
            st.session_state.access_token = access_token

        #st.write('Now presenting second button - ')
        #if st.session_state.sheet_share==True:

    #if st.button('new_button'):
     #   st.write('new button here')
    if st.button('Share spreadsheet'):
        #st.write(st.session_state)
        #st.write('hello')
        st.session_state.share_sheet = True

    if st.session_state.share_sheet:
        #st.write('now sharing the sheet')

        spreadsheet_url = st.text_input("Enter the Spreadsheet URL")

        #st.write(f'Here is spreadsheet_url: {spreadsheet_url}')
        #st.write(f"Access token: {st.session_state.access_token}")
        if spreadsheet_url:
            #st.write(f"Still have access_token?: {st.session_state.access_token}")

            # Acquire access to sheet
            try:
                client_id_secret = get_secret('Amazon_email_automation_gsheet_token_acquisition', as_dict=True)

                #st.write(f"Session state: {st.session_state}")
                stored_token_dict = {
                    "access_token": st.session_state['access_token'],
                    "client_id": client_id_secret['client_id'],
                    "client_secret": client_id_secret['client_secret'],
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "scopes": ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
                }
                outcome = new_share_serv_account_sheet(spreadsheet_url, stored_token_dict)
                st.success(outcome)
            except:
                st.error('Please ensure that you have authorised the app to access your google sheet, by clicking on the Authorise button')

    st.info("""Please ensure that you have shared the Google Spreadsheet with the tool, by first clicking on the 'Authorise' & 'Share spreadsheet' buttons""", icon="ℹ️")

    #End of credentials component
    #######################################################################

@integrated_tool("RSA Asset Combinations")
def rsa_asset_combinations():
    def aggregate_combinations(all_combinations):
        """Aggregate impressions for the exact same asset combinations across
        multiple ads."""

        if all_combinations.empty:
            return pd.DataFrame()

        grouping = [
            "headline_1",
            "headline_2",
            "headline_3",
            "description_1",
            "description_2"
        ]

        df = (
            all_combinations.groupby(grouping, sort=False, dropna=False).agg(
                impressions=("impressions", "sum"),
                ad_count=("impressions", "size")
            ).reset_index()
        )

        df = df.sort_values("impressions", ascending=False, ignore_index=True)
        df["impressions_percentage"] = df["impressions"] / df["impressions"].sum()
        df = df.round(4)
        df.index.name = "rank"
        df.index = df.index + 1
        return df

    markdown = """

        Part of [ASAP Auditor](https://datastudio.google.com/u/0/reporting/5c6da703-6c0b-46ac-980f-5cb910c445b4)
        creative reporting, this real-time report lists the impressions served per
        asset combinations across responsive search ads for a given Google Ads
        account and time period. Check out the
        <a href="User_guide" target="_self">user guide</a> for detailed
        instructions.

        """
    st.markdown(markdown, unsafe_allow_html=True)

    customer_id = st_utils.ga_account_selector(st_key="rsa_cid")
    start_date, end_date = st_utils.date_picker(st_key="rsa_date")

    expanded = st_utils.keys_exist("rsa_expander_")
    with st.expander("Optional filters", expanded=expanded):
        campaign_name_filter = st.text_input(
            label="Campaign name contains",
            key="rsa_expander_campaign_name_filter",
            help="""Case-insensitive. If set, the report will only contain asset
                combinations for ads where the campaign name contains this text."""
        ) or None

        ad_group_name_filter = st.text_input(
            label="Ad group name contains",
            key="rsa_expander_ad_group_name_filter",
            help="""Case-insensitive. If set, the report will only contain asset
                combinations for ads where the ad group name contains this text."""
        ) or None

        label_id = st_utils.ga_label_selector(
            customer_id,
            st_key="rsa_expander_label_filter"
        ) or None

    button_disabled = True if customer_id == '' else False
    if st.button("Run report", type="primary", disabled=button_disabled):
        with st.spinner("Running report..."):
            all_combinations = ga_loaders.load_rsa_asset_combinations(
                customer_id,
                start_date=start_date,
                end_date=end_date,
                campaign_name_filter=campaign_name_filter,
                ad_group_name_filter=ad_group_name_filter,
                label_id=label_id
            )

            st.session_state.rsa_all_combinations = all_combinations
            st.session_state.rsa_unique_combinations = aggregate_combinations(
                all_combinations
            )

            #New -
            # log tool use for Tool Tracker
            app_env = os.environ.get("APP_ENV")
            custom_params = {"environment": app_env}
            log_tool_tracker("mfg_mt_hub_rsa_asset_combinations", "Tool Executed", custom_params=custom_params)


    if 'rsa_all_combinations' not in st.session_state:
        st.stop()

    st.markdown("""---""")

    if len(st.session_state.rsa_all_combinations) == 0:
        st.error("Report returned with empty results.")
        st.stop()

    st.success("""Success. Use one of the options below to export your
        report.""")

    file_name = f"asset_combinations_{customer_id}_{start_date}_{end_date}"
    st_utils.download_panel(
        file_name=file_name,
        dfs={
            "all_asset_combinations": st.session_state.rsa_all_combinations,
            "unique_asset_combinations": st.session_state.rsa_unique_combinations
        }
    )


@integrated_tool("Mini BPFL")
def mini_bplf():
    import re
    import enum
    import functools
    import pandas as pd
    import streamlit as st
    import utils.streamlit_utils as st_utils

    from dataclasses import dataclass
    from datetime import date, datetime, timedelta
    from utils.google_ads_utils import loaders

    #import 02_mini_BPFL

    REGISTERED_CHECKS = []  # All possible checks
    FLAGS = []  # All entities flagged during the current run

    @enum.unique
    class CheckLevel(enum.Enum):
        CAMPAIGN = "CAMPAIGN"
        AD_GROUP = "AD_GROUP"
        AD = "AD"

    @dataclass
    class Check:
        name: str
        flag_name: str
        description: str
        level: str
        function: str

    def check(name: str, level: str):
        """Decorator to register a function as a check."""

        def decorator_check(func):
            check = Check(
                name=name,
                flag_name=func.__name__,
                description=func.__doc__,
                level=level,
                function=func
            )
            REGISTERED_CHECKS.append(check)

            @functools.wraps(func)
            def wrapper_check(*args, **kwargs):
                return func(*args, **kwargs)

            return wrapper_check

        return decorator_check

    def get_checks_by_level(level):
        return [check for check in REGISTERED_CHECKS if check.level == level]

    def insert_check_expander(label, checks, expanded):
        """Generate an st.expander section and populate it with a st.checkbox for
        every check."""
        selected_checks = []
        with st.expander(label, expanded=expanded):
            for check in checks:
                check_selector = st.checkbox(
                    label=check.name,
                    key=f"mini_expander_{check.flag_name}",
                    help=check.description
                )
                st.write(f"flag_name: `{check.flag_name}`")
                if check_selector:
                    selected_checks.append(check)
                    if check.name == "Overdue Ad":
                        st.date_input(
                            label="Run overdue ad check as of",
                            key="mini_param_today"
                        )
        return selected_checks

    def flag(entity, flag_name, flag_comment):
        """Flag a campaign, ad group or ad for violating a specific check."""
        FLAGS.append([
            entity.campaign_name,
            entity.campaign_id,
            getattr(entity, "ad_group_name", None),
            getattr(entity, "ad_group_id", None),
            getattr(entity, "ad_id", None),
            getattr(entity, "ad_type", None),
            flag_name,
            flag_comment
        ])

    # Campaign level checks

    @check("Payment Mode Clicks", level=CheckLevel.CAMPAIGN)
    def camp_payment_mode_clicks(campaign):
        """Flags campaigns not set to pay for clicks."""

        if campaign.payment_mode != "CLICKS":
            flag(campaign, "camp_payment_mode_clicks", "Campaign payment mode should be set to clicks")

    @check("Ending Soon :new:", level=CheckLevel.CAMPAIGN)
    def camp_ending_soon(campaign):
        """Flags campaigns ending within the next 5 days."""

        today_plus_5 = date.today() + timedelta(days=5)
        if campaign.end_date <= today_plus_5:
            flag(campaign, "camp_ending_soon", f"Campaign set to end on {campaign.end_date}")

    # Ad group level checks

    # @check("Name ", level=CheckLevel.AD_GROUP)
    # def ag_name(ad_group):
    #     """Flags ad groups with a specific name."""
    #     ad_group_name = "Hybrid | GDN Txt+Ban | RMKT | Pixel 7 Pro ~ X-Product"
    #     if ad_group.ad_group_name == ad_group_name:
    #         flag(ad_group, "ag_dummy", f"Ad group is named '{ad_group_name}'")

    # Ad level checks

    @check("Overdue Ad", level=CheckLevel.AD)
    def ad_overdue_ad(ad):
        """Flags ads with a passed `Ends: YYYY-MM-DD` label, where YYYY-MM-DD is the
        last day the ad can be live on."""
        for label in ad.labels:
            if match := re.search(r'^Ends: (.+)$', label):
                date_string = match.group(1)
                try:
                    end_date = datetime.strptime(date_string, "%Y-%m-%d").date()
                except ValueError:
                    # TODO: log error here
                    flag(ad, "ad_overdue_ad",
                         f"The ad's end date label ({label}) is incorrectly formatted, see the user guide for formatting instructions")
                else:
                    if end_date < st.session_state.mini_param_today:
                        flag(ad, "ad_overdue_ad", f"This ad should not be live after {end_date}")

    @check("Under Review", level=CheckLevel.AD)
    def ad_under_review(ad):
        """Flags ads with under review Google Ads policy approval status."""

        if ad.review_status == "REVIEW_IN_PROGRESS":
            flag(ad, "ad_under_review", "Ad is under review")

    @check("Limited Status", level=CheckLevel.AD)
    def ad_limited_status(ad):
        """Flags ads with limited delivery Google Ads policy approval status."""

        if ad.approval_status in ["APPROVED_LIMITED", "AREA_OF_INTEREST_ONLY"]:
            flag(ad, "ad_limited_status", ad.policy_details)

    @check("Disapproved Status", level=CheckLevel.AD)
    def ad_disapproved_status(ad):
        """Flags ads with disapproved Google Ads policy approval status."""

        if ad.approval_status == "DISAPPROVED":
            flag(ad, "ad_disapproved_status", ad.policy_details)

    @check("RDA Autogen Video", level=CheckLevel.AD)
    def ad_rda_autogen_video(ad):
        """"Flags if a responsive display ad's "Use auto-generated video" field is enabled."""

        if ad.ad_type == "Responsive display ad":
            if ad.responsive_display_ad["enable_autogen_video"]:
                flag(ad, "ad_rda_autogen_video", "Ad had auto-generated videos enabled")

    @check("Ad No Clicktracker", level=CheckLevel.AD)
    def ad_no_clicktracker(ad):
        """Flags ads with a missing tracking template, except for the following ad
        types which do not use a tracking template: *Text ad*, *Expanded text ad*,
        *In-feed video ad*, *Mobile app installs ad v2*, *Mobile app engagement ad
        v2*, *Third party ad*."""

        skipped = [
            "Text ad",
            "Expanded text ad",
            "In-feed video ad",
            "Mobile app installs ad v2",
            "Mobile app engagement ad v2",
            "Third party ad"
        ]
        if ad.ad_type in skipped:
            return

        if getattr(ad, "tracking_template", None) is None:
            flag(ad, "ad_no_clicktracker", "Ad has no tracking template")

    markdown = """

        A set of experimental safety checks based on real-time account data covering
        Google Ads campaigns, ad groups and ads. Check out the
        <a href="User_guide" target="_self">user guide</a> for detailed
        instructions.

        """
    st.markdown(markdown, unsafe_allow_html=True)

    customer_id = st_utils.ga_account_selector(st_key="mini_cid")

    campaign_checks = insert_check_expander(
        label="Campaign level checks",
        checks=get_checks_by_level(CheckLevel.CAMPAIGN),
        expanded=st_utils.keys_exist("mini_expander_camp_")
    )

    ad_group_checks = insert_check_expander(
        label="Ad Group level checks",
        checks=get_checks_by_level(CheckLevel.AD_GROUP),
        expanded=st_utils.keys_exist("mini_expander_ag_")
    )

    ad_checks = insert_check_expander(
        label="Ad level checks",
        checks=get_checks_by_level(CheckLevel.AD),
        expanded=st_utils.keys_exist("mini_expander_ad_")
    )

    num_selected_checks = len(campaign_checks) + len(ad_group_checks) + len(ad_checks)
    if num_selected_checks == 0:
        st.warning("""No checks selected - pick at least one under the expandable
            sections above.""")

    button_disabled = customer_id == '' or num_selected_checks == 0
    if st.button("Run checks", type="primary", disabled=button_disabled):

        app_env = os.environ.get("APP_ENV")
        custom_params = {"environment": app_env}
        log_tool_tracker("mfg_mt_hub_mini_bpfl", "Tool Executed", custom_params=custom_params)

        campaign_counter = 0
        ad_group_counter = 0
        ad_counter = 0

        if campaign_checks:
            with st.spinner("Loading campaign data..."):
                campaign_data = loaders.load_campaigns(customer_id)
            with st.spinner("Running campaign checks..."):
                for campaign_counter, campaign in enumerate(campaign_data, start=1):
                    for check in campaign_checks:
                        check.function(campaign)

        if ad_group_checks:
            with st.spinner("Loading ad group data..."):
                ad_group_data = loaders.load_ad_groups(customer_id)
            with st.spinner("Running ad group checks..."):
                for ad_group_counter, ad_group in enumerate(ad_group_data, start=1):
                    for check in ad_group_checks:
                        check.function(ad_group)

        if ad_checks:
            with st.spinner("Loading ads data..."):
                ads_data = loaders.load_ads(customer_id)
            with st.spinner("Running ad checks..."):
                for ad_counter, ad in enumerate(ads_data, start=1):
                    for check in ad_checks:
                        check.function(ad)

        st.session_state.mini_campaign_counter = campaign_counter
        st.session_state.mini_ad_group_counter = ad_group_counter
        st.session_state.mini_ad_counter = ad_counter
        st.session_state.mini_flags = FLAGS

    if 'mini_flags' not in st.session_state:
        st.stop()

    st.markdown("""---""")

    # Inject CSS to hide index column when using st.table
    # https://docs.streamlit.io/knowledge-base/using-streamlit/hide-row-indices-displaying-dataframe
    hide_table_row_index = """
                <style>
                thead tr th:first-child {display:none}
                tbody th {display:none}
                </style>
                """
    st.markdown(hide_table_row_index, unsafe_allow_html=True)

    columns = ["Campaigns checked", "Ad groups checked", "Ads checked"]
    data = [
        st.session_state.mini_campaign_counter,
        st.session_state.mini_ad_group_counter,
        st.session_state.mini_ad_counter
    ]
    st.table(pd.DataFrame(data=[data], columns=columns))

    if len(st.session_state.mini_flags) == 0:
        st.success(f"No flags found.")
        st.stop()

    st.error(f"""{len(st.session_state.mini_flags)} flags found. Use one of the
        options below to export your results.""")

    columns = [
        "campaign_name",
        "campaign_id",
        "ad_group_name",
        "ad_group_id",
        "ad_id",
        "ad_type",
        "flag_name",
        "flag_comment"
    ]
    df = pd.DataFrame(data=st.session_state.mini_flags, columns=columns)
    st_utils.download_panel(file_name=f"flags_{customer_id}", dfs={"flags": df})




Tool = st.sidebar.selectbox(
    label='Select a Tool',
    options=TOOLS.keys()
)

st.title(f"{Tool}")
TOOLS[Tool]()
