
import os
import re
import string
import sys
import json
import streamlit as st
from streamlit.web.server.websocket_headers import _get_websocket_headers


def get_iap_email():
    """Return the current user's email address if they've authenticated though
    GCP Identity-Aware Proxy (IAP) or alternatively the value of the
    IAP_USER_EMAIL environment variable if they didn't (e.g. during local
    testing).

    ValueError will be raised if the user's email cannot be determined
    using the above strategies.

    WARNING: Make sure you understand that attackers bypassing IAP can forge the
    X-Goog-Authenticated-User-Email header, and the security risks this poses.

    https://cloud.google.com/iap/docs/identity-howto
    https://github.com/streamlit/streamlit/pull/5457

    """
    headers = _get_websocket_headers() # Requires streamlit >= 1.14.0
    iap_header = headers.get("X-Goog-Authenticated-User-Email", "")
    if match := re.match(r"accounts.google.com:(.+)", iap_header):
        return match.group(1)
    elif user_email := os.environ.get("IAP_USER_EMAIL"):
        return user_email
    raise ValueError("The user's email address cannot be determined")


def log_map(event, custom_params=None, MAP_TOOL_ID="mfg_media_tech_hub"):
    """Submit a log to Media Technology Analytics Platform (MAP).
    https://insidemedia.sharepoint.com/sites/MediaTechnologyAnalyticsPlatform
    """
    st.write("Logging event to MAP")
    st.write(f"event: {event}")
    st.write(f"custom_params: {custom_params}")
    st.write(f"MAP_TOOL_ID: {MAP_TOOL_ID}")
    # Must be a JSON-serialized string if set
    if custom_params is not None:
        custom_params = json.dumps(custom_params)

    entry = dict(
        em_tool_tracker=True,
        tool_id=MAP_TOOL_ID,
        event=event,
        user_email=get_iap_email(),
        custom_params=custom_params
    )
    st.write('here is the entry:')
    st.write(json.dumps(entry))
    # Flush or set the `PYTHONUNBUFFERED` environment variable to get your logs
    # instantly forwarded to Cloud Logging
    # https://stackoverflow.com/a/61024169
    sys.stdout.flush()



