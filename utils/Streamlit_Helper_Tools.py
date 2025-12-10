
import streamlit as st
import os
import numpy as np
import requests
from google.auth.transport.requests import Request
from google.oauth2 import id_token as google_id_token
from google.cloud import scheduler_v1
from google.cloud.scheduler_v1.types import HttpTarget, OidcToken
import json
from google.cloud import firestore
import firebase_admin
from firebase_admin import credentials
import pandas as pd
import os
import json
from google.cloud import secretmanager
import gspread
import os


os.environ["GOOGLE_CLOUD_PROJECT"] = 'essence-mt-mfg-clienttools'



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

def log_tool_tracker(event, _EM_TOOL_TRACKER_TOOL_ID, custom_params=None):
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
    sys.stdout.flush()

def get_secret(secret_name, *, as_dict):
    """Retrieve the latest version of a secret from GCP Secret Manager (the
    runtime service account must have Secret Accessor right to the secret).

    The secret value will be returned as a dictionary if as_dict is set to True
    which is useful for loading Service Account JSON keyfile credentials. Else
    the secret value will be returned as a string.
    """
    project_id = os.environ["GOOGLE_CLOUD_PROJECT"]
    secret_client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_name}/versions/latest"
    response = secret_client.access_secret_version(request={"name": name})
    credentials = response.payload.data.decode("UTF-8")
    if as_dict:
        return json.loads(response.payload.data.decode("UTF-8"))
    return credentials

def firebase_init():
    if 'fire_base_initialise' not in st.session_state:
        #st.write('firebase not yet initialised')
        cred = get_secret(
            secret_name="Amazon_email_automation_FireStore_Credentials",
            as_dict=False)
        init = firebase_admin.initialize_app(cred)
        st.session_state.fire_base_initialise = init
        return init
    else:
        #st.write('firebase has already been initialised!')
        init = st.session_state.fire_base_initialise
        return init

def send_firestore_data(report_name, data, user):
    try:
        firebase_init()
    except ValueError:
        pass
    db = firestore.Client()
    doc_ref = db.collection(user).document(report_name)
    doc_ref.set(data)
    return 'Data stored successfully in Firestore!'

def delete_report(report_name, user):
    #st.write('now employing the delete report function')
    db = firestore.Client()
    doc_ref = db.collection(user).document(report_name)
    doc = doc_ref.get()
    if doc.exists:
        doc_ref.delete()  # Delete the document
        #st.success(f"'{report_name}' report successfully deleted.")
        return 'success'
    else:
        st.success(f"No report named '{report_name}' found in {user}'s collection.")
        return None

def retrieve_report(report_name, user):
    db = firestore.Client()
    doc_ref = db.collection(user).document(report_name)
    doc = doc_ref.get()
    if doc.exists:
        return doc.to_dict()
    else:
        return None

#certainly need this

def retrieve_all_reports(user):
    # get_secret function retrieves the credentials
    cred_json = get_secret(
        secret_name="Amazon_email_automation_FireStore_Credentials",
        as_dict=True)  # Assuming that it will be a dict

    try:
        # Check if firebase is already initialized
        firebase_admin.get_app()
    except ValueError:
        # If not, then initialize firebase
        cred = credentials.Certificate(cred_json)
        firebase_admin.initialize_app(cred)

    #st.write('everything working up to this point (including get secret)')

    db = firestore.Client()

    #st.write('got the db')

    docs = db.collection(user).stream()
    all_reports = []

    for doc in docs:
        all_reports.append(doc.to_dict())

    df = pd.DataFrame(all_reports)
    #st.write(f'Here is the df: {df}')
    return df


def retrieve_all_reports_old(user):
    db = firestore.Client()
    docs = db.collection(user).stream()
    all_reports = []

    for doc in docs:
        all_reports.append(doc.to_dict())

    df = pd.DataFrame(all_reports)
    return df

def get_amazon_email_service_account_secret():
    """Retrieve gspread service account credentials from GCP Secret Manager."""

    credentials = get_secret(
        secret_name="Amazon_Email_Cloud_Function_Secret",
        as_dict=False
    )
    return credentials


# Create a function to convert list to string
def convert_list_to_string(element):
    if isinstance(element, list):
        return ', '.join(element)
    else:
        return element

def run_report(spreadsheet_url, subject_lines, target_tab, group_by_campaign):

    if type(subject_lines) == list and len(subject_lines)==1:
        subject_lines = subject_lines[0]

    if ',' in subject_lines:
        subject_lines = [line.strip() for line in subject_lines.split(',')]

    else:
        # Otherwise, make it a single-item list
        subject_lines = [subject_lines]

    # Convert numpy.bool_ to native Python bool
    group_by_campaign = group_by_campaign.item() if isinstance(group_by_campaign,
                                                               np.bool_) else group_by_campaign

    data = {
        "spreadsheet_url": spreadsheet_url,
        "subject_lines": subject_lines,
        "target_tab": target_tab,
        "group_by_campaign": group_by_campaign
    }

    cloud_function_url = "https://europe-west2-essence-mt-mfg-clienttools.cloudfunctions.net/SEM_DSP_All_Regions_Amazon_automation_secure"
    auth_req = Request()

    id_token = google_id_token.fetch_id_token(auth_req, cloud_function_url)
    headers = {
        'Authorization': f'Bearer {id_token}',
        'Content-Type': 'application/json'
    }
    response = requests.post(cloud_function_url, data=json.dumps(data), headers=headers)

    #st.write('Have just executed the function!')
    response_json = response.json()
    status = response_json['status']
    message = response_json['message']

    if response.status_code == 200 and status == 'success':
        st.success(message)
    elif response.status_code == 200 and status == 'warning':
        st.warning(message)
    else:
        st.error(f'Error running Amazon Email automation: {message}')


def update_schedule(job_name, data, selected_time, selected_time_zone):
    # Get the existing job

    client = scheduler_v1.CloudSchedulerClient()
    project_id = "essence-mt-mfg-clienttools"
    location_id = "europe-west2"  # e.g. "us-central1"
    service_account_email = "amazon-cloud-function-trigger@essence-mt-mfg-clienttools.iam.gserviceaccount.com"
    #cloud_function_url = "https://europe-west2-essence-mt-mfg-clienttools.cloudfunctions.net/SEM_DSP_All_Regions_Amazon_automation"
    cloud_function_url = "https://europe-west2-essence-mt-mfg-clienttools.cloudfunctions.net/SEM_DSP_All_Regions_Amazon_automation_secure_v2"


    job_path = client.job_path(project_id, location_id, job_name)
    job = client.get_job(name=job_path)

    # Update the details
    job.http_target.uri = cloud_function_url
    job.http_target.http_method = scheduler_v1.HttpMethod.POST
    job.http_target.body = json.dumps(data).encode()
    job.http_target.oidc_token.service_account_email = service_account_email
    job.http_target.oidc_token.audience = cloud_function_url
    job.http_target.headers = {'Content-type': 'application/json'}
    job.schedule = f"{selected_time.minute} {selected_time.hour} * * *"
    job.time_zone = selected_time_zone

    # Use the client to send the job update request.
    response = client.update_job(job=job)
    st.success(f"Updated job: {response.name}")

def write_to_sheet(access_token):
    import requests
    spreadsheet_id = '1gEuLeB7LD5jV2hpRC7hIIlmEW1wAxhtmEfdffnIdPMo'
    range_ = 'Sheet1!A1:B2'
    data = {
        'values': [
            ['Access token', access_token]
        ]
    }

    url = f'https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{range_}:append'

    # Include 'valueInputOption' in the URL as a query parameter
    url += '?valueInputOption=USER_ENTERED'

    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }

    # Make a POST request to append data to the sheet
    response = requests.post(url, json=data, headers=headers)

    if response.status_code == 200:
        return 'Data successfully appended to the sheet!'
    else:
        return 'Failed to append data to the sheet:', {response.text}


def return_auth_code_from_url():
    # Get the query parameters from the URL
    query_params = st.experimental_get_query_params()
    # Retrieve the value of the 'code' parameter
    if not query_params:
        #st.write('no code yet')
        return None
    else:
        code_value = query_params.get('code', [''])[0]
        # Print the 'code' value
        return code_value


def get_token_from_auth_code(client_id, client_secret, redirect_uri, authorization_code):
    #st.write('starting get_token')
    import requests

    # Define the token endpoint URL for Google authentication
    token_endpoint = 'https://accounts.google.com/o/oauth2/token'

    # Define the grant type as 'authorization_code'
    grant_type = 'authorization_code'

    # Prepare the request payload
    payload = {
        'code': authorization_code,
        'client_id': client_id,
        'client_secret': client_secret,
        'redirect_uri': redirect_uri,
        'grant_type': grant_type
    }
    # Make a POST request to the token endpoint to exchange the authorization code for an access token
    response = requests.post(token_endpoint, data=payload)
    # Retrieve the access token from the response
    access_token = response.json().get('access_token')
    return access_token

class SessionState(object):
    def __init__(self, **kwargs):
        for key, val in kwargs.items():
            setattr(self, key, val)

    def get(**kwargs):
        if 'session_state' not in st.session_state:
            st.session_state['session_state'] = SessionState(**kwargs)
        else:
            for key, val in kwargs.items():
                if not hasattr(st.session_state['session_state'], key):
                    setattr(st.session_state['session_state'], key, val)

        return st.session_state['session_state']

def get_dataframe_from_url(spreadsheet_url, tab):
    from google.oauth2.service_account import Credentials
    scope = ['https://www.googleapis.com/auth/drive']
    #secret_name = 'Amazon_email_automation_serv_secret'

    creds_dict = get_secret(
        secret_name="Amazon_email_automation_serv_secret",
        as_dict=True)

    #creds_dict = get_secret(secret_name, True)  # Assuming this is a function that retrieves your service account info
    creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
    client = gspread.authorize(creds)

    # Extract spreadsheet ID from URL
    spreadsheet_id = spreadsheet_url.split("/d/")[1].split("/")[0]
    spreadsheet = client.open_by_key(spreadsheet_id)
    sheet = spreadsheet.worksheet(tab)
    values = sheet.get_all_values()

    # Create a DataFrame
    headers = values.pop(0)
    df = pd.DataFrame(values, columns=headers)
    df.loc[len(df)] = [None] * len(df.columns)
    return df

