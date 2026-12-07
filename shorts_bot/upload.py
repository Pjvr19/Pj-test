"""YouTube upload via Data API v3 (OAuth; token is stored). In CI, set YT_CLIENT_SECRET / YT_TOKEN_JSON."""
import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
HERE = os.path.dirname(os.path.abspath(__file__))
SECRETS, TOKEN = os.path.join(HERE, "client_secret.json"), os.path.join(HERE, "token.json")

def _service():
    if os.getenv("YT_TOKEN_JSON"):  # CI: secrets passed as env vars
        open(TOKEN, "w").write(os.environ["YT_TOKEN_JSON"])
    if os.getenv("YT_CLIENT_SECRET"):
        open(SECRETS, "w").write(os.environ["YT_CLIENT_SECRET"])
    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(SECRETS, SCOPES)
            creds = flow.run_local_server(port=0)  # one-time browser login
        open(TOKEN, "w").write(creds.to_json())
    return build("youtube", "v3", credentials=creds)

def upload(path, title, description, tags, privacy="private"):
    if "#shorts" not in description.lower():
        description += "\n#Shorts"
    body = {"snippet": {"title": title[:100], "description": description, "tags": tags, "categoryId": "24"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    req = _service().videos().insert(part="snippet,status", body=body,
                                     media_body=MediaFileUpload(path, chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return f"https://youtube.com/shorts/{resp['id']}"
