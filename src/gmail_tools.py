import os.path
import base64
import mimetypes
from email.message import EmailMessage

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_core.tools import tool

# Defines the access scopes for the Gmail API
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]

def get_gmail_service():
    """
    Authenticates with the Google Gmail API and returns a service object.
    Handles token creation, validation, and refreshing.
    """
    creds = None
    # The file token.json stores the user's access and refresh tokens.
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # Ensure you have a 'credentials.json' file from Google Cloud Platform
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)

@tool
def search_emails(query: str, max_results: int = 5) -> list:
    """
    Searches for emails in the user's Gmail inbox based on a query.
    Returns a list of email details including ID, snippet, subject, and sender.
    """
    try:
        service = get_gmail_service()
        results = (
            service.users()
            .messages()
            .list(userId="me", q=query, maxResults=max_results)
            .execute()
        )
        messages = results.get("messages", [])

        if not messages:
            return ["No messages found matching the query."]

        output = []
        for message in messages:
            msg = (
                service.users()
                .messages()
                .get(userId="me", id=message["id"], format="metadata", metadataHeaders=["Subject", "From"])
                .execute()
            )
            headers = msg["payload"]["headers"]
            subject = next((h["value"] for h in headers if h["name"] == "Subject"), "No Subject")
            sender = next((h["value"] for h in headers if h["name"] == "From"), "Unknown Sender")
            output.append({
                "id": msg["id"],
                "snippet": msg["snippet"],
                "subject": subject,
                "from": sender,
            })
        return output
    except HttpError as error:
        return [f"An error occurred: {error}"]

@tool
def read_email_body(message_id: str) -> str:
    """
    Reads the full body of a specific email given its ID.
    Returns the decoded email body as plain text, truncated to 4000 characters.
    """
    try:
        service = get_gmail_service()
        msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
        payload = msg.get("payload", {})
        parts = payload.get("parts", [])
        body_text = ""

        def decode_part(part):
            """Helper function to decode a single part of the email body."""
            body_data = part.get("body", {}).get("data")
            if body_data:
                return base64.urlsafe_b64decode(body_data).decode("utf-8")
            return ""

        if parts:
            for part in parts:
                if part["mimeType"] == "text/plain":
                    body_text = decode_part(part)
                    break
        elif "body" in payload:
             body_text = decode_part(payload)

        if not body_text:
            return "Could not find a plain text body for this email."

        return body_text[:4000] # Truncate for performance
    except HttpError as error:
        return f"An error occurred: {error}"

@tool
def send_email(to: str, subject: str, body: str, cc: str = None, bcc: str = None) -> dict:
    """
    Sends an email to a specified recipient.
    Args:
        to: The primary recipient's email address.
        subject: The subject line of the email.
        body: The plain text content of the email.
        cc: (Optional) Carbon copy recipients.
        bcc: (Optional) Blind carbon copy recipients.
    """
    try:
        service = get_gmail_service()
        message = EmailMessage()
        message.set_content(body)
        message["To"] = to
        message["Subject"] = subject
        if cc:
            message["Cc"] = cc
        if bcc:
            message["Bcc"] = bcc

        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        create_message = {"raw": encoded_message}

        sent_message = (
            service.users()
            .messages()
            .send(userId="me", body=create_message)
            .execute()
        )
        return {"status": "success", "message_id": sent_message["id"]}
    except HttpError as error:
        return {"status": "error", "message": f"An error occurred: {error}"}

@tool
def create_draft(to: str, subject: str, body: str) -> dict:
    """
    Creates a draft email in the user's Gmail account.
    The draft is not sent until the user sends it from Gmail.
    """
    try:
        service = get_gmail_service()
        message = EmailMessage()
        message.set_content(body)
        message["To"] = to
        message["Subject"] = subject

        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        create_message = {"message": {"raw": encoded_message}}

        draft = (
            service.users()
            .drafts()
            .create(userId="me", body=create_message)
            .execute()
        )
        return {"status": "success", "draft_id": draft["id"]}
    except HttpError as error:
        return {"status": "error", "message": f"An error occurred: {error}"}
