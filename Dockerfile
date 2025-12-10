#Base Image to use
# FROM python:3.10.6-slim - leaves it pending
FROM python:3.9.8-slim

#Expose port 8080
EXPOSE 8080

#Copy Requirements.txt file into app directory
COPY requirements.txt app/requirements.txt

#install all requirements in requirements.txt
RUN pip install -r app/requirements.txt

#Copy all files in current directory into app directory
COPY . /app

#Change Working Directory to app directory
WORKDIR /app

#Run the application with additional config from under /.streamlit/config.toml
ENTRYPOINT ["streamlit", "run", "Welcome.py"]