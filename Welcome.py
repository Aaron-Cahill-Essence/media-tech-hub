import sys
import logging
import streamlit as st
import utils.streamlit_utils as st_utils
from streamlit.web.server.websocket_headers import _get_websocket_headers
from utils.streamlit_utils import log_tool_tracker, get_iap_email
import os


# Submit a log without custom parameters
from utils.tool_tracker_utils import log_map

#_MAP_TOOL_ID = "test_streamlit_iap"
#log_map(event, custom_params=None, MAP_TOOL_ID="mfg_media_tech_hub")
# Submit a log without custom parameters


#log_map("Tracking test run")
# Submit a log with custom parameters

import json  # Required for json.dumps

app_env = os.environ.get("APP_ENV")
custom_params = {"environment": str(app_env)}
# Serializing the dictionary to a JSON string
log_tool_tracker("mfg_media_tech_hub", "MT_Tool_hub_loaded", {"environment": app_env})

st.set_page_config(
    page_title="Welcome",
    page_icon="media/em_logo.ico",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': None
    }
)
st_utils.update_session_state()

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


# Show a generic message for uncaught app exceptions with no traceback displayed
# to the user, but the original uncaught exception and its traceback will still
# be printed to the console, adapted from:
# https://discuss.streamlit.io/t/code-snippet-set-up-a-custom-exception-handler-for-uncaught-exceptions/14000

UNCAUGHT_EXCEPTION_MESSAGE = ("An error occured while running your tool. Try"
                              " again after refreshing the page or contact the Media Tech team if the"
                              " issue persists.")


class ToolError(Exception):
    """A user-facing uncaught app exception."""


#def new_uncaught_handler(e):
    # For some reason Streamlit will repeatedly call new_uncaught_handler() with
    # ToolError error instances when trying to handle an uncaught exception
    # which would result in duplicated log entries, isinstance(e, ToolError)
    # yields False for some reason
 #   if str(e) != UNCAUGHT_EXCEPTION_MESSAGE:
 #       logger.exception(e)
 #   e = ToolError(UNCAUGHT_EXCEPTION_MESSAGE)
 #   old_uncaught_handler(e)


#script_runner = sys.modules["streamlit.runtime.scriptrunner.script_runner"]
#old_uncaught_handler = script_runner.handle_uncaught_app_exception
#script_runner.handle_uncaught_app_exception = new_uncaught_handler

markdown = """
    #### MFG Media Tech Hub

    > The MFG Media Tech Hub is a collection of automated tools developed by
    > Essence's Media Technology team for various MFG teams globally. 

    >Please check out the <a href="User_guide" target="_self">user guide</a> for detailed
    >instructions on each tool.
    >
    > Need help, wanna share feedback or have new tool ideas? ...reach out to
    > the Media Tech team at mediatechnology@mediafuturesgroup.com.

    """

st.markdown(markdown, unsafe_allow_html=True)
