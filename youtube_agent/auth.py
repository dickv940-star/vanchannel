"""Login ke akun Google/YouTube (OAuth). Token disimpan di token.json."""
import json
import os
from functools import lru_cache
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
CLIENT_FILE = Path("client_secret.json")
TOKEN_FILE = Path("token.json")


@lru_cache(maxsize=1)
def get_credentials() -> Credentials:
    creds = None
    token_env = os.getenv("GOOGLE_TOKEN_JSON")  # dipakai di GitHub Actions
    if token_env:
        creds = Credentials.from_authorized_user_info(json.loads(token_env), SCOPES)
    elif TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())

    if not creds or not creds.valid:
        if token_env:
            raise RuntimeError("GOOGLE_TOKEN_JSON tidak valid/kedaluwarsa. Login ulang di laptop lalu perbarui secret.")
        if not CLIENT_FILE.exists():
            raise RuntimeError("File client_secret.json belum ada. Lihat README bagian 'Siapkan akses YouTube'.")
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_FILE), SCOPES)
        creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json())
    return creds


def youtube_service():
    return build("youtube", "v3", credentials=get_credentials())


def analytics_service():
    return build("youtubeAnalytics", "v2", credentials=get_credentials())
