import os
from pathlib import Path
from dotenv import load_dotenv

import spotipy
from spotipy.oauth2 import SpotifyOAuth

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

UTILS_DIR = BASE_DIR / "utils"
CLIENT_SECRET_FILE = UTILS_DIR / "google-credentials.json"
TOKEN_FILE = UTILS_DIR / "token.json"

GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]

SPOTIFY_SCOPES = (
    "user-modify-playback-state user-read-playback-state user-read-currently-playing"
)


def get_spotify_client() -> spotipy.Spotify | None:
    """Retorna o cliente autenticado do Spotify Desktop/Web API."""
    client_id = os.getenv("SPOTIPY_CLIENT_ID")
    client_secret = os.getenv("SPOTIPY_CLIENT_SECRET")
    redirect_uri = os.getenv("SPOTIPY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

    if not client_id or not client_secret:
        return None

    cache_path = UTILS_DIR / ".spotify_cache"

    auth_manager = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope=SPOTIFY_SCOPES,
        cache_path=str(cache_path),
        open_browser=False,  # for wsl only
    )
    return spotipy.Spotify(auth_manager=auth_manager)


def get_google_credentials() -> Credentials | None:
    """Gere os tokens OAuth2 para os serviços Google (Calendar e Gmail)."""
    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), GOOGLE_SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        elif CLIENT_SECRET_FILE.exists():
            flow = InstalledAppFlow.from_client_secrets_file(
                str(CLIENT_SECRET_FILE),
                GOOGLE_SCOPES,
                redirect_uri="urn:ietf:wg:oauth:2.0:oob",
            )
            auth_url, _ = flow.authorization_url(prompt="consent")
            print(f"\nAcesse o link abaixo no navegador para autorizar:")
            print(f"{auth_url}\n")
            code = input(
                "Cole o código de autorização gerado pelo Google aqui: "
            ).strip()
            flow.fetch_token(code=code)
            creds = flow.credentials
            with open(TOKEN_FILE, "w") as token:
                token.write(creds.to_json())
        else:
            print(f"[AUTH ERROR] Arquivo nao encontrado: {CLIENT_SECRET_FILE}")
            return None

    return creds


def get_calendar_service():
    """Retorna o cliente pronto para chamadas à Google Calendar API."""
    creds = get_google_credentials()
    if not creds:
        return None
    return build("calendar", "v3", credentials=creds)


def get_gmail_service():
    """Retorna o cliente pronto para chamadas à Gmail API."""
    creds = get_google_credentials()
    if not creds:
        return None
    return build("gmail", "v1", credentials=creds)
