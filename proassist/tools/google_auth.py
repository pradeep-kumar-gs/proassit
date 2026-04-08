"""Shared Google OAuth helper for Calendar + Gmail.

The first run requires an interactive browser flow (bootstrap_oauth.py).
Subsequent runs use the saved refresh token from .env to mint access tokens
silently — works headless on Cloud Run.
"""
import os
from typing import Optional

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request


# Combined scopes for Calendar + Gmail. Use the same OAuth client for both.
SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.compose",
]


def get_credentials() -> Credentials:
    """Build OAuth credentials from refresh token in env. Refreshes as needed.

    Raises:
        RuntimeError: if env vars are missing — user must run bootstrap_oauth.py.
    """
    client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET")
    refresh_token = os.environ.get("GOOGLE_OAUTH_REFRESH_TOKEN")

    if not (client_id and client_secret and refresh_token):
        raise RuntimeError(
            "Google OAuth not initialized. Run scripts/bootstrap_oauth.py first "
            "to grant access and save the refresh token to .env."
        )

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )

    # Mint a fresh access token from the refresh token
    creds.refresh(Request())
    return creds
