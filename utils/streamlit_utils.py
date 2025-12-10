"""A set of Streamlit helper functions used across several pages."""

import re
import json
import hashlib
import gspread
import pandas as pd
import streamlit as st
from utils import gcp_utils
from datetime import date, timedelta
from utils.google_ads_utils import loaders
from streamlit.web.server.websocket_headers import _get_websocket_headers
import sys
import os
import re
import json

def st_spinner(message):
    """Decorator to show a st.spinner whith a custom message while executing the
    decorated function."""
    def decorator_spinner(func):
        def wrapper_spinner(*args, **kwargs):
            with st.spinner(message):
                return func(*args, **kwargs)
        return wrapper_spinner
    return decorator_spinner

def update_session_state():
    """Session state is currently not automatically preserved when switching 
    between pages, it must be manually copied at the top of every page, see:

    https://github.com/streamlit/streamlit/issues/4989
    
    This ensures that widgets *which specify their own keys* maintain their
    values within a session when the user switches between multiple pages.
    
    """
    for key, val in st.session_state.items():
        # Avoid `StreamlitAPIException: Values for st.form cannot be set using
        # st.session_state` errors
        if "FormSubmitter" not in key: 
            st.session_state[key] = val


def keys_exist(key_prefix: str):
    """Return True if st.session_state has at least one entry with a key name
    starting with key_prefix and a truthy value, False otherwise.
    
    This is currently used for keeping st.expanders expanded when users switch
    between pages.
    
    """
    for key, value in st.session_state.items():
        if key.startswith(key_prefix) and value:
            return True
    return False


def get_iap_email():
    """Return the current user's email address if they've authenticated though
    GCP Identity-Aware Proxy (IAP) or None if they didn't (e.g. during local
    testing).
    
    https://cloud.google.com/iap/docs/identity-howto

    """

    # WARNING: You should not rely on the X-Goog-Authenticated-User-Email header
    # for security mechanisms (e.g. determining user access) as attackers
    # bypassing IAP can forge this header, see:
    # https://cloud.google.com/iap/docs/signed-headers-howto

    headers = _get_websocket_headers()
    iap_header = headers.get("X-Goog-Authenticated-User-Email", "")
    if match := re.match(r"accounts.google.com:(.+)", iap_header):
        return match.group(1)


def log_tool_tracker(_EM_TOOL_TRACKER_TOOL_ID, event, custom_params=None):
    """Submit a log to eM Tool Tracker.
    https://insidemedia.sharepoint.com/sites/EMToolTracker
    """
    # Must be a JSON-serialized string if set
    if custom_params is not None:
        custom_params = json.dumps(custom_params)

    entry = dict(
        em_tool_tracker=True,
        tool_id=_EM_TOOL_TRACKER_TOOL_ID,
        event=event,
        user_email=get_iap_email(),
        custom_params=custom_params
    )

    print(json.dumps(entry))
    # Flush or set the `PYTHONUNBUFFERED` environment variable to get your logs
    # instantly forwarded to Cloud Logging
    # https://stackoverflow.com/a/61024169
    sys.stdout.flush()


def hash_email(email):
    "MD5 hash an email address"
    return hashlib.md5(email.encode('utf-8')).hexdigest()


@st_spinner("Loading accounts...")
def ga_account_selector(*, st_key):
    """Insert a drowdown selector (st.selectbox) with options containing all
    enabled non-mananger child accounts under the "MCC: Google Marketing -
    Global - Agency Essence" (CID: 8527778834) Google Ads manager account.
    
    Options will be displayed as 'customer_id - customer_name' but the return
    value will only contain the customer_id (e.g. '1234567890') for the selected
    option. The first option in the dropdown will be an empty string to serve as
    a default 'nothing is selected' option.

    Newly created accounts might take up-to 24h to be included due to caching
    with @st.cache_data used on the underlying load_child_accounts()
    function.

    Returns:
        (str): The customer_id (e.g. '1234567890') for the selected Google Ads
            account.

    """

    @st.cache_data(ttl=86400, show_spinner=False)
    def load_child_accounts(manager_customer_id: str):
        return loaders.load_child_accounts(manager_customer_id)

    def format_account(account_id):
        # First row/option should be rendered as empty (i.e. '')
        if account_id == "":
            return ""
        # Other rows/options should be rendered as: 'account_id - account_name'
        df_row = accounts.loc[accounts['account_id'] == account_id]
        return df_row.iloc[0,0] + " - " + df_row.iloc[0,1]

    MFG_MCC_CID = "8527778834"
    accounts = [["", None]] # Initialise with first placeholder row
    accounts = accounts + load_child_accounts(MFG_MCC_CID)
    accounts = pd.DataFrame(accounts, columns=["account_id","account_name"])

    customer_id = st.selectbox(
        label="Google Ads account",
        options=accounts,
        format_func=format_account,
        key=st_key,
        help="""Only enabled non-manager accounts sitting under the "MCC: Google
            Marketing - Global - Agency Essence" (CID: 8527778834) manager
            account can be selected. Brand new accounts might take up-to 24
            hours to show up in the drop-down list."""
    )

    if customer_id == '':
        # First empty string row/option is selected
        st.warning("""No Google Ads account selected - pick one from the
            drop-down list above.""")

    return customer_id


@st_spinner("Loading labels...")
def ga_label_selector(customer_id: str, *, st_key):
    """Insert a drowdown selector (st.selectbox) with options containing all
    enabled labels under a given Google Ads client account.
    
    Options will be displayed as the label_name (e.g. 'Evergreen') but the
    return value will only contain the label_id (e.g. '1234567890') for the
    selected option. The first option in the dropdown will be an empty string to
    serve as a default 'nothing is selected' option.

    Newly created labels might take up-to 24h to be included due to caching with
    @st.cache_data used on the underlying load_labels() function.

    Returns:
        (str): The label_id (e.g. '1234567890') for the selected Google Ads
            label.

    """

    @st.cache_data(ttl=86400, show_spinner=False)
    def load_labels(customer_id: str):
        label_dict = loaders.load_labels(customer_id)
        labels = [[key,value] for key, value in label_dict.items()]
        return labels

    def format_label(label_id):
        # First row/option should be rendered as empty (i.e. '')
        if label_id == "":
            return ""
        # Other rows/options should be rendered as: 'label_id'
        df_row = labels.loc[labels['label_id'] == label_id]
        return df_row.iloc[0,1]


    labels = [["", None]] # Initialise with first placeholder row
    if customer_id != "":
        labels = labels + load_labels(customer_id)
    labels = pd.DataFrame(labels, columns=["label_id","label_name"])

    selectbox_disabled = True if customer_id == '' else False
    label_id = st.selectbox(
        label="Google Ads label",
        options=labels,
        format_func=format_label,
        key=st_key,
        help="""If set, the report will only contain data for ads which are
            tagged with the selected label at the time of running the report.
            Drop-down is disabled until a Google Ads account is selected from
            the account selector above - options only include enabled labels
            under the selected account. Brand new labels might take up-to 24
            hours to show up in the drop-down list.""",
        disabled=selectbox_disabled
    )

    return label_id


def date_picker(*, st_key):
    """Insert a st.date_input-based date picker defaulting to last 30 days time
    period.
    
    Returns:
        (start_date, end_date) tuple corresponding to the user selected time
            period, start_date and end_date will be the same date if the user
            selected a single day only.
    """

    # Cannot implement this with a range-based single st.date_input until the
    # following issue is fixed:
    # https://github.com/streamlit/streamlit/issues/5571
    
    # Last 30 days default value should be set via st.session_state and not via
    # value keyword to avoid 'The widget with key "xxx" was created with a
    # default value but also had its value set via the Session State API.'
    # warnings:
    # https://discuss.streamlit.io/t/why-do-default-values-cause-a-session-state-warning/15485/7

    today = date.today()
    today_minus_30 = today - timedelta(days=30)

    start_key = f'{st_key}_start_date'
    if start_key not in st.session_state:
        st.session_state[start_key] = today_minus_30

    start_date = st.date_input(
        label="Start date",
        max_value=today,
        key=start_key
    )

    end_key = f'{st_key}_end_date'
    if end_key not in st.session_state:
        st.session_state[end_key] = today
    else:
        start_date = st.session_state[start_key]
        end_date = st.session_state[end_key]
        if end_date < start_date:
            st.session_state[end_key] = start_date
            st.warning(f"End date was adjusted to {start_date} as it cannot be"
                "before start date.")

    end_date = st.date_input(
        label="End date",
        max_value=today,
        key=end_key
    )

    return start_date, end_date


@st_spinner("Preparing CSV file...")
@st.cache_data(show_spinner=False)
def df_to_csv(df):
    """Convert a pd.DataFrame to CSV."""
    print("CSV converted")
    return df.to_csv().encode('utf-8-sig')


def download_panel(file_name, dfs):
    """Insert a st.tabs-based section with options to export data to GSheet or
    CSV.
    
    file_name will be used as the name of the GSheet document being created but
    is not used for CSV files.

    data should be a dict of pd.DataFrames where item keys (str) will be used as
    the individual sheet names for GSheet documents, and as file name for CSV
    files. Item values (pd.DataFrame) will be used as the data written to
    individual sheets for GSheet documents, and as the file content for CSV
    files."""

    @st_spinner("Preparing GSheet...")
    def write_to_gsheet(dfs, email):
        """Write data to a newly created GSheet shared with email, and return
        the GSheet's URL."""
        credentials = gcp_utils.get_secret(
            secret_name="mfg-media-tech-hub-gspread",
            as_dict=True
        )
        gc = gspread.service_account_from_dict(credentials)
        sh = gc.create(file_name)
        print(f"Created GSheet: {sh.id}")

        total_cells = 0
        gsheet_cell_limit = 10_000_000
        for sheet_name, df in dfs.items():
            rows, columns = df.shape
            total_cells += columns # Header row
            total_cells += rows * columns

            if total_cells > gsheet_cell_limit:
                df = pd.DataFrame(
                    data=["This report would increase the document's total cell"
                        f" count to {total_cells:,} but only"
                        f" {gsheet_cell_limit:,} cells can be written to a"
                        " single Google Sheet document"],
                    columns=["ERROR"]
                )

            df = df.fillna('') # gspread would otherwise throw InvalidJSONError
            worksheet = sh.add_worksheet(sheet_name, rows=1, cols=1)
            worksheet.update([df.columns.values.tolist()] + df.values.tolist())
        
        sh.del_worksheet(sh.get_worksheet_by_id(0))
        sh.share(email, perm_type='user', role='writer')
        return sh.url

    tab1, tab2 = st.tabs(["GSheet", "CSV"])

    with tab1:
        st.write("""Export your data into a newly created GSheet which will be
            shared with the email address you provide.""")
        valid_domains = [
            "essenceglobal.com",
            "mediafuturesgroup.com",
            "google.com"
        ]
        with st.form("gsheet_export"):
            iap_email = get_iap_email()
            prefill = iap_email if iap_email else ''
            email = st.text_input("Enter your email address", value=prefill)
            
            if st.form_submit_button("Export to Gsheet"):
                if email == "":
                    st.error("No email address provided.")
                elif email.split("@")[-1] not in valid_domains:
                    st.error(f"""You can only share the GSheet with users or
                        groups from the following domains:
                        {', '.join(valid_domains)}""")
                else:
                    gsheet_url = write_to_gsheet(dfs, email)
                    st.write(f"Report downloaded to GSheet. [Open sheet]({gsheet_url})")

    with tab2:
        st.write("""Click on the button(s) below to download your CSV
            report(s).""")
        for sheet_name, df in dfs.items():
            csv_file_name = f"{sheet_name}.csv"
            st.download_button(
                label=csv_file_name,
                data=df_to_csv(df),
                file_name=csv_file_name,
                mime='text/csv',
            )