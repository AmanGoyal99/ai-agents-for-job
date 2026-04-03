"""
utils/gmail.py — Shared Gmail + OAuth credential helpers.
Extracted from agent.py; expanded to support Sheets OAuth scope.
"""

import os
import pickle
import base64
from email.mime.text import MIMEText

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build


def get_credentials(credentials_file: str, token_file: str, scopes: list):
    """Return raw Google OAuth credentials (reused by gspread for Sheets)."""
    creds = None
    if os.path.exists(token_file):
        with open(token_file, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, scopes)
            creds = flow.run_local_server(port=0)
        with open(token_file, "wb") as f:
            pickle.dump(creds, f)

    return creds


def get_gmail_service(
    credentials_file: str = "gmail_credentials.json",
    token_file: str = "token.pickle",
    scopes: list = None,
):
    """Authenticate and return a Gmail API service object."""
    if scopes is None:
        scopes = ["https://www.googleapis.com/auth/gmail.send"]
    creds = get_credentials(credentials_file, token_file, scopes)
    return build("gmail", "v1", credentials=creds)


def send_email(
    to: str,
    subject: str,
    body: str,
    credentials_file: str = "gmail_credentials.json",
    token_file: str = "token.pickle",
) -> dict:
    """Send an email via Gmail API. Returns {status, message_id} or {error}."""
    try:
        service = get_gmail_service(credentials_file, token_file)
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        result = service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return {"status": "sent", "message_id": result["id"]}
    except Exception as e:
        return {"error": str(e)}
