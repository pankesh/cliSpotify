"""
Spotify OAuth2 authentication via the spotipy library.

Credentials are stored in ~/.config/cli-anything-spotify/.
Set env vars SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET (or run `auth login`).
"""

import os
import json
import webbrowser
from pathlib import Path

import spotipy
from spotipy.oauth2 import SpotifyOAuth, SpotifyClientCredentials


CONFIG_DIR = Path.home() / ".config" / "cli-anything-spotify"
CREDS_FILE = CONFIG_DIR / "credentials.json"
CACHE_FILE = CONFIG_DIR / ".spotify_token_cache"

SCOPES = " ".join([
    "user-read-playback-state",
    "user-modify-playback-state",
    "user-read-currently-playing",
    "playlist-read-private",
    "playlist-read-collaborative",
    "playlist-modify-public",
    "playlist-modify-private",
    "user-library-read",
    "user-library-modify",
    "user-read-private",
    "user-read-email",
    "user-top-read",
    "user-read-recently-played",
])


def _load_credentials() -> dict:
    """Load client_id / client_secret from file or environment."""
    creds = {}
    if CREDS_FILE.exists():
        try:
            creds = json.loads(CREDS_FILE.read_text())
        except (json.JSONDecodeError, OSError) as e:
            raise RuntimeError(
                f"Credentials file is unreadable ({e}). "
                "Run: cli-anything-spotify auth login"
            ) from e

    client_id = os.environ.get("SPOTIFY_CLIENT_ID") or creds.get("client_id", "")
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET") or creds.get("client_secret", "")
    redirect_uri = os.environ.get("SPOTIFY_REDIRECT_URI") or creds.get("redirect_uri", "http://localhost:8888/callback")

    return {
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
    }


def save_credentials(client_id: str, client_secret: str, redirect_uri: str = "http://localhost:8888/callback") -> None:
    """Persist credentials to config file with secure permissions set atomically."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    data = json.dumps({
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
    }, indent=2).encode()
    fd = os.open(str(CREDS_FILE), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def clear_credentials() -> None:
    """Remove stored credentials and token cache."""
    if CREDS_FILE.exists():
        CREDS_FILE.unlink()
    if CACHE_FILE.exists():
        CACHE_FILE.unlink()


def get_client() -> spotipy.Spotify:
    """
    Return an authenticated spotipy.Spotify client.
    Raises RuntimeError if credentials are not configured.
    """
    creds = _load_credentials()
    if not creds["client_id"] or not creds["client_secret"]:
        raise RuntimeError(
            "Spotify credentials not configured. "
            "Run: cli-anything-spotify auth login\n"
            "Or set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET env vars."
        )

    auth_manager = SpotifyOAuth(
        client_id=creds["client_id"],
        client_secret=creds["client_secret"],
        redirect_uri=creds["redirect_uri"],
        scope=SCOPES,
        cache_path=str(CACHE_FILE),
        open_browser=False,
    )
    return spotipy.Spotify(auth_manager=auth_manager)


def get_auth_status() -> dict:
    """Return authentication status info."""
    creds = _load_credentials()
    has_creds = bool(creds["client_id"] and creds["client_secret"])
    has_token = CACHE_FILE.exists()

    user_info = {}
    token_error = None
    if has_creds and has_token:
        try:
            sp = get_client()
            me = sp.current_user()
            user_info = {
                "id": me.get("id"),
                "display_name": me.get("display_name"),
                "email": me.get("email"),
                "product": me.get("product"),
            }
        except Exception as e:
            token_error = str(e)

    result = {
        "credentials_configured": has_creds,
        "token_cached": has_token,
        "redirect_uri": creds["redirect_uri"],
        "user": user_info,
    }
    if token_error:
        result["token_error"] = token_error
    return result


def initiate_auth_flow(client_id: str, client_secret: str, redirect_uri: str = "http://localhost:8888/callback") -> str:
    """
    Save credentials and return the authorization URL the user must visit.
    After visiting and approving, the user pastes back the redirected URL.
    """
    save_credentials(client_id, client_secret, redirect_uri)
    auth_manager = SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope=SCOPES,
        cache_path=str(CACHE_FILE),
        open_browser=False,
    )
    return auth_manager.get_authorize_url()


def complete_auth_flow(response_url: str) -> dict:
    """Complete OAuth flow by exchanging the redirected URL for a token."""
    from urllib.parse import urlparse, parse_qs
    parsed = urlparse(response_url)
    params = parse_qs(parsed.query)
    if "error" in params:
        raise RuntimeError(
            f"Spotify authorization denied: {params['error'][0]}. "
            "Please retry: cli-anything-spotify auth login"
        )
    creds = _load_credentials()
    auth_manager = SpotifyOAuth(
        client_id=creds["client_id"],
        client_secret=creds["client_secret"],
        redirect_uri=creds["redirect_uri"],
        scope=SCOPES,
        cache_path=str(CACHE_FILE),
        open_browser=False,
    )
    code = auth_manager.parse_response_code(response_url)
    token_info = auth_manager.get_access_token(code)
    return {"authenticated": True, "expires_at": token_info.get("expires_at")}
