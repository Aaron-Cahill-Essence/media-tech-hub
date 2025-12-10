

import streamlit as st
from utils.Streamlit_Helper_Tools import retrieve_all_reports, run_report, delete_report
from utils.Streamlit_Helper_Tools import send_firestore_data, get_secret, convert_list_to_string
from utils.streamlit_utils import log_tool_tracker
from google.oauth2 import service_account
from google.cloud import scheduler_v1
from google.cloud.scheduler_v1.types import HttpTarget, OidcToken
import datetime
import json
import os


def handle_schedule_report(user, report):
    st.session_state.schedule_report = True
    schedule_name = report['Scheduled'].iloc[0]
    if schedule_name:
        job_name, selected_time, selected_time_zone_updated = populate_boxes_using_sched(schedule_name)

    else:
        job_name = st.text_input("Enter the Job Name", "")
        selected_time = st.time_input("Select the time (in 24-hour format)", value=datetime.time(0, 0))

        time_zone_options = [
            "Europe/London",
            "America/New_York",
            "Asia/Tokyo",
        ]
        selected_time_zone_updated = st.selectbox("Select required time zone", time_zone_options)

    report_name = report['Report_Name'].tolist()[0]
    spreadsheet_url = report['Spreadsheet_Url'].tolist()[0]
    subject_lines = report['Email_Subject_Line'].tolist()[0]
    target_tab = report['Tab'].tolist()[0]
    group_by_campaign = report['Group_By_Campaign'].tolist()[0]

    data = {
        "spreadsheet_url": spreadsheet_url,
        "subject_lines": [subject_lines],
        "target_tab": target_tab,
        "group_by_campaign": group_by_campaign
    }

    # Set your project, location, and service account information
    project_id = "essence-mt-mfg-clienttools"

    # Convert from time zone into location id
    location_time_zone_dict = {'Europe/London': 'europe-west2', 'America/New_York': 'us-central1',
                               'Asia/Tokyo': 'asia-northeast1'}
    location_id = location_time_zone_dict[f'{selected_time_zone_updated}']
    service_account_email = "amazon-cloud-function-trigger@essence-mt-mfg-clienttools.iam.gserviceaccount.com"
    cloud_function_url = "https://europe-west2-essence-mt-mfg-clienttools.cloudfunctions.net/SEM_DSP_All_Regions_Amazon_automation_secure"

    # Set up the Cloud Scheduler client
    # import scheduler_v1
    client = scheduler_v1.CloudSchedulerClient()
    parent = f"projects/{project_id}/locations/{location_id}"

    # Create a new job
    job = {
        "name": client.job_path(project_id, location_id, job_name),
        "http_target": HttpTarget(
            uri=cloud_function_url,
            http_method=scheduler_v1.HttpMethod.POST,
            body=json.dumps(data).encode(),
            oidc_token=OidcToken(
                service_account_email=service_account_email,
                audience=cloud_function_url,
            ),
            headers={'Content-type': 'application/json'},
        ),
        "schedule": f"{selected_time.minute} {selected_time.hour} * * *",
        "time_zone": selected_time_zone_updated
    }

    ## Create the Cloud Scheduler job
    # Button to confirm the schedule creation
    if st.button('Confirm Schedule'):
        # If there's an existing job, ask for confirmation to delete
        if schedule_name:
            #retrieve the details of the original
            existing_job_details = get_cloud_scheduler_job_details(project_id, schedule_name)

            if len(existing_job_details) > 1:
                existing_job_name, existing_time, selected_time_zone, location_id = existing_job_details[0], \
                existing_job_details[1], existing_job_details[2], existing_job_details[3]

            location_time_zone_dict = {'Europe/London': 'europe-west2', 'America/New_York': 'us-central1',
                                       'Asia/Tokyo': 'asia-northeast1'}
            location_id = location_time_zone_dict[f'{selected_time_zone}']

            job_name_path = client.job_path(project_id, location_id, existing_job_name)
            client.delete_job(name=job_name_path)
            #st.write('Original schedule deleted')

        # st.write('Schedule has been created!')
        response = client.create_job(parent=parent, job=job)

        # update the report - to now say scheduled is true:

        data = {
            "Report_Name": report_name,
            "Spreadsheet_Url": spreadsheet_url,
            "Email_Subject_Line": subject_lines,
            "Tab": target_tab,
            "Group_By_Campaign": group_by_campaign,
            "Scheduled": job_name
        }

        outcome = send_firestore_data(report_name, data, user)
        return data



def confirm_creation_of_report(data, user):
    outcome = send_firestore_data(data["Report_Name"], data, user)
    st.session_state.df_created = retrieve_all_reports(user)

    # Update the session state
    st.session_state.all_reports = retrieve_all_reports(user)
    # st.success('Report has been edited')

    st.success(f'Report {data["Report_Name"]} has been created!')
    # st.write(st.session_state)

def populate_boxes_using_sched(schedule_name):
    #st.write('Now retrieving schedule details, to pre-populate boxes')

    project_id = "essence-mt-mfg-clienttools"
    existing_job_details = get_cloud_scheduler_job_details(project_id, schedule_name)

    if len(existing_job_details) > 1:
        found_job_name, existing_time, selected_time_zone, location_id = existing_job_details[0], existing_job_details[1], existing_job_details[2], existing_job_details[3]

    parts = existing_time.split(" ")[1:2] + existing_time.split(" ")[0:1]
    #st.write('here are the parts')
    #st.write(parts)
    existing_hour, existing_minute = map(safe_int, parts)
    existing_time = datetime.time(existing_hour, existing_minute)

    # pre-populate inputs with existing job details
    job_name = st.text_input("Enter the Job Name", found_job_name)
    selected_time = st.time_input("Select the time (in 24-hour format)", value=existing_time)
    selected_time_zone_updated = st.selectbox("Select required time zone",
                                      ["Europe/London", "America/New_York", "Asia/Tokyo"],
                                      index=["Europe/London", "America/New_York", "Asia/Tokyo"].index(
                                          selected_time_zone))

    return job_name, selected_time, selected_time_zone_updated

def safe_int(value, default=0):
    try:
        return int(value)
    except ValueError:
        return default



def handle_create_new_report_input():
    new_report_name = st.text_input("What do you want to name your saved report? (This can be anything you wish)", key='new_report_name')
    spreadsheet_url = st.text_input("Enter the Spreadsheet URL", key='Spreadsheet_Url')
    subject_lines = st.text_input("Email Subject Line (This is the same as the report created within Amazon)", key='subject_lines')
    target_tab = st.text_input("Enter name of Tab", key='Tab')
    group_by_campaign = st.checkbox('Group by Campaign', key='Group_By_Campaign')

    return {
        "Report_Name": new_report_name,
        "Spreadsheet_Url": spreadsheet_url,
        "Email_Subject_Line": subject_lines,
        "Tab": target_tab,
        "Group_By_Campaign": group_by_campaign,
        "Scheduled": False
    }

def get_filtered_df(selected_report, user):
    """Retrieve the filtered DataFrame for the selected report."""
    df = retrieve_all_reports(user)
    filtered_df = df[df['Report_Name'] == selected_report]
    return filtered_df[
        ['Report_Name', 'Email_Subject_Line', 'Tab', 'Group_By_Campaign', 'Spreadsheet_Url', 'Scheduled']]

def retrieve_and_display_reports(user):
    st.session_state.stored_reports_df = retrieve_all_reports(user)
    st.session_state['show_reports'] = True
    st.session_state['retrieve_reports'] = False
    st.session_state['create_new_report'] = False

def selected_report(df, widget_key=None):
    options = ['All Reports'] + list(df['Report_Name'])
    selected_report = st.selectbox('Report_Name', options, key=widget_key)

    if selected_report == 'All Reports':
        return df[['Report_Name', 'Email_Subject_Line', 'Tab', 'Group_By_Campaign', 'Spreadsheet_Url', 'Scheduled']]

    return df[df['Report_Name'] == selected_report][['Report_Name', 'Email_Subject_Line', 'Tab', 'Group_By_Campaign', 'Spreadsheet_Url', 'Scheduled']]


#Will return true if len res = 1
def show_additional_buttons(res):
    return len(res) == 1

def initialize_session_state(keys: list, default_value=False):
    """Ensure the given keys are initialized in session state."""
    for key in keys:
        st.session_state.setdefault(key, default_value)

def safe_int(value, default=0):
    try:
        return int(value)
    except ValueError:
        return default

def handle_run_report(report):
    if st.button('Run report'):

        app_env = os.environ.get("APP_ENV")
        log_tool_tracker("amazon_email_automation", "Tool Executed",
                         {"environment": app_env})

        st.success('Now running report')
        report_name = report['Report_Name'].iloc[0]
        spreadsheet_url = report['Spreadsheet_Url'].iloc[0]
        subject_lines = report['Email_Subject_Line'].iloc[0]
        target_tab = report['Tab'].iloc[0]
        group_by_campaign = report['Group_By_Campaign'].iloc[0]
        #st.write(group_by_campaign)

        if spreadsheet_url and subject_lines and target_tab:
            run_report(spreadsheet_url, subject_lines, target_tab, group_by_campaign)
        else:
            st.write('please ensure spreadsheet_url, subject_lines, and target_tab are filled out')

def handle_delete_report(user, report):
    if st.button('Delete report') or st.session_state.get('delete_report', False):
        report_name = report['Report_Name'].tolist()[0]
        outcome = delete_report(report_name, user)

        #Ensure you delete the schedule also
        schedule_name = report['Scheduled'].iloc[0]

        if schedule_name:
            project_id = "essence-mt-mfg-clienttools"
            client = scheduler_v1.CloudSchedulerClient()
            existing_job_details = get_cloud_scheduler_job_details(project_id, schedule_name)

            if len(existing_job_details) > 1:
                existing_job_name, existing_time, selected_time_zone, location_id = existing_job_details[0], \
                    existing_job_details[1], existing_job_details[2], existing_job_details[3]

            location_time_zone_dict = {'Europe/London': 'europe-west2', 'America/New_York': 'us-central1',
                                       'Asia/Tokyo': 'asia-northeast1'}
            location_id = location_time_zone_dict[f'{selected_time_zone}']
            # st.write(f"location id of original: {location_id}")

            job_name_path = client.job_path(project_id, location_id, existing_job_name)
            client.delete_job(name=job_name_path)

        return outcome

service_account_email = "amazon-cloud-function-trigger@essence-mt-mfg-clienttools.iam.gserviceaccount.com"

def get_cloud_scheduler_job_details(project_id, job_name):
    #st.write(f"Running : get_cloud_scheduler_job_details")

    secret_name = "Amazon_email_automation_FireStore_Credentials"
    credentials_dict = get_secret(secret_name, as_dict=True)

    credentials = service_account.Credentials.from_service_account_info(
        credentials_dict, scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )

    client = scheduler_v1.CloudSchedulerClient(credentials=credentials)

    locations = ['europe-west2', 'us-central1', 'asia-northeast1']

    for location in locations:
        parent_path = f'projects/{project_id}/locations/{location}'

        try:
            for job in client.list_jobs(parent=parent_path):
                found_job_name = job.name.split('/')[-1]

                if found_job_name == job_name:
                    #st.write(f"Found the job: {found_job_name} in location {location}")

                    selected_time = job.schedule
                    selected_time_zone = job.time_zone

                    location_time_zone_dict = {
                        'Europe/London': 'europe-west2',
                        'America/New_York': 'us-central1',
                        'Asia/Tokyo': 'asia-northeast1'
                    }

                    location_id = location_time_zone_dict.get(selected_time_zone, "Unknown")
                    return [found_job_name, selected_time, selected_time_zone, location_id]

        except Exception as e:
            st.write(f"An error occurred: {e}")

    st.write(f"No job found with the name {job_name} in project {project_id}.")
    return None

def handle_edit_report(user, report):
    # Edit report
    if st.button('Edit report') or st.session_state.get('Edit_report', False):
        st.session_state.Edit_report = True
        st.session_state.schedule_report = False
        report_name = report['Report_Name'].tolist()[0]
        spreadsheet_url = report['Spreadsheet_Url'].tolist()[0]
        subject_lines = report['Email_Subject_Line'].tolist()[0]
        target_tab = report['Tab'].tolist()[0]
        group_by_campaign = report['Group_By_Campaign'].tolist()[0]
        scheduled = report['Scheduled'].tolist()[0]

        # Initialize session state for edited_report_name if not already done

        # Create the text input widget using session state
        new_report_name = st.text_input(
            "What do you want to name your saved report? (This can be anything you wish)",
            value=report_name)

        spreadsheet_url = st.text_input("Enter the Spreadsheet URL",
                                        value=spreadsheet_url)

        subject_lines = st.text_input("What name did you give your report within Amazon?",
                                      value=subject_lines)

        target_tab = st.text_input("Enter required Target Tab",
                                   value=target_tab)

        group_by_campaign = st.checkbox('Group by Campaign',
                                        value=group_by_campaign)

        # st.session_state.show_confirm_edit_button = True

        if st.button('Confirm Edit of Report'):
            data = {
                "Report_Name": new_report_name,
                "Spreadsheet_Url": spreadsheet_url,
                "Email_Subject_Line": subject_lines,
                "Tab": target_tab,
                "Group_By_Campaign": group_by_campaign,
                "Scheduled": scheduled
            }
            outcome = send_firestore_data(new_report_name, data, user)
            return data



