# gmail_tools.py
import os.path
import base64
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from langchain_core.tools import tool

# This scope allows reading email metadata and bodies
SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def get_gmail_service():
    """Authenticates with Google and returns a Gmail service object."""
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)

@tool
def search_emails(query: str, max_results: int = 5) -> list:
    """
    Searches for emails in the user's Gmail inbox based on a query.
    Returns a list of email IDs, snippets, subjects, and senders.
    """
    service = get_gmail_service()
    results = service.users().messages().list(userId="me", q=query, maxResults=max_results).execute()
    messages = results.get("messages", [])
    
    output = []
    if not messages:
        return ["No messages found."]
    else:
        for message in messages:
            msg = service.users().messages().get(userId="me", id=message["id"], format="metadata", metadataHeaders=["Subject", "From", "Date"]).execute()
            output.append({
                "id": msg["id"],
                "snippet": msg["snippet"],
                "subject": next(h["value"] for h in msg["payload"]["headers"] if h["name"] == "Subject"),
                "from": next(h["value"] for h in msg["payload"]["headers"] if h["name"] == "From"),
            })
    return output

@tool
def read_email_body(message_id: str) -> str:
    """
    Reads the full body of a specific email given its ID.
    Returns the decoded email body as plain text, truncated to 4000 characters.
    """
    service = get_gmail_service()
    msg = service.users().messages().get(userId="me", id=message_id, format="full").execute()
    payload = msg.get("payload", {})
    parts = payload.get("parts", [])
    
    body_text = ""
    
    # Try to get the body from the main payload first
    if "data" in payload.get("body", {}):
        data = payload["body"]["data"]
        body_text = base64.urlsafe_b64decode(data).decode("utf-8")
    
    # If the email is multipart, find the text/plain part
    elif parts:
        for part in parts:
            if part["mimeType"] == "text/plain":
                if "data" in part.get("body", {}):
                    data = part["body"]["data"]
                    body_text = base64.urlsafe_b64decode(data).decode("utf-8")
                    break
    
    if not body_text:
        return "Could not find a plain text body for this email."
        
    # Truncate to prevent overflowing the model's context window
    return body_text[:4000]