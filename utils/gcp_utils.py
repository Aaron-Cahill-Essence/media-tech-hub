"""A set of GCP helper functions used across several pages."""



import streamlit as st
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import os
import json
from google.cloud import secretmanager
import os
os.environ["GOOGLE_CLOUD_PROJECT"] = 'essence-mt-mfg-clienttools'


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



def share_serv_account_sheet(spreadsheet_url, stored_token_dict):
    #st.write(f'Now starting share_serv_account_sheet: {share_serv_account_sheet}')
    creds = Credentials.from_authorized_user_info(stored_token_dict)
    drive_service = build('drive', 'v3', credentials=creds)

    # Extract file ID from URL
    file_id = spreadsheet_url.split("/d/")[1].split("/")[0]

    # Define the role and type for the new permission.
    def_permission = {
        'type': 'user',
        'role': 'writer',
        'emailAddress': 'amazon-email-automation-aaron@essence-mt-mfg-clienttools.iam.gserviceaccount.com'
    }
    # Create a new permission.
    drive_service.permissions().create(
        fileId=file_id,
        body=def_permission,
        fields='id',
    ).execute()
    return 'The service account has been given access to the sheet.'


def access_token_from_auth_code(client_id, client_secret, redirect_uri, authorization_code):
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


def set_button_state(button_name, boolean=False):
    if button_name not in st.session_state:
        st.session_state[button_name] = boolean
        return st.session_state[button_name]

def new_share_serv_account_sheet(spreadsheet_url, stored_token_dict):
    # Ensure stored_token_dict contains an access token
    if 'access_token' not in stored_token_dict:
        raise ValueError("stored_token_dict must contain a valid 'access_token' key.")

    # Construct credentials from stored_token_dict
    creds = Credentials(token=stored_token_dict['access_token'])

    drive_service = build('drive', 'v3', credentials=creds)

    # Extract file ID from URL
    file_id = spreadsheet_url.split("/d/")[1].split("/")[0]

    # Define the role and type for the new permission.
    def_permission = {
        'type': 'user',
        'role': 'writer',
        'emailAddress': 'amazon-email-automation-aaron@essence-mt-mfg-clienttools.iam.gserviceaccount.com'
    }

    # Create a new permission.
    drive_service.permissions().create(
        fileId=file_id,
        body=def_permission,
        fields='id',
    ).execute()

    return 'This app can now send your Amazon data to your google spreadsheet.'


def return_auth_code_from_url():
    # Get the query parameters from the URL
    query_params = st.experimental_get_query_params()

    # Retrieve the value of the 'code' parameter
    if not query_params:
        return None
    else:
        code_value = query_params.get('code', [''])[0]
        # Print the 'code' value
        #st.write(f'writing code value: {code_value}')
        return code_value

def set_button_state(button_name, boolean=False):
    if button_name not in st.session_state:
        st.session_state[button_name] = boolean
        return st.session_state[button_name]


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


def return_auth_code_from_url():
    # Get the query parameters, after the ?, from the active URL of the page at hand
    query_params = st.experimental_get_query_params()
    # Retrieve the value of the 'code' parameter
    if query_params:
        code_value = query_params.get('code', [''])[0]
        # Print the 'code' value
        #st.write(f'writing code value: {code_value}')
        return code_value
    else:
        return None


def share_serv_account_sheet(spreadsheet_url, stored_token_dict):
    creds = Credentials.from_authorized_user_info(stored_token_dict)
    drive_service = build('drive', 'v3', credentials=creds)

    # Extract file ID from URL
    file_id = spreadsheet_url.split("/d/")[1].split("/")[0]

    # Define the role and type for the new permission.
    def_permission = {
        'type': 'user',
        'role': 'writer',
        'emailAddress': 'amazon-email-automation-aaron@essence-mt-mfg-clienttools.iam.gserviceaccount.com'
    }
    # Create a new permission.
    drive_service.permissions().create(
        fileId=file_id,
        body=def_permission,
        fields='id',
    ).execute()
    return 'Success! The Amazon Email Automation tool can now send reports to your Google Spreadsheet'

def get_refresh_and_access_token_from_auth_code(client_id, client_secret, redirect_uri, authorization_code):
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
    payload = {
        'client_id': client_id,
        'redirect_uri': redirect_uri,
        'response_type': 'code',
        #'scope': 'https://www.googleapis.com/auth/userinfo.email',  # example scope
        'access_type': 'offline',
        'prompt': 'consent'
    }

    # Make a POST request to the token endpoint to exchange the authorization code for an access token
    response = requests.post(token_endpoint, data=payload)
    # Retrieve the access token from the response

    refresh_token = response.json().get('refresh_token')
    #st.write(f'Here is refresh token: {refresh_token}')
    access_token = response.json().get('access_token')
    #st.write(f'Here is access token: {access_token}')

    return refresh_token, access_token
