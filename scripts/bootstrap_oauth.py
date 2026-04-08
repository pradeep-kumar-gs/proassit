"""One-time OAuth setup script.

Run this once locally. It opens a browser, you sign in with the Google account
whose Calendar + Gmail you want ProAssist to access, and saves the refresh
token to .env so the agents can use it silently from then on (including on
Cloud Run).

Usage:
    cd multi_agent
    source venv/bin/activate
    python scripts/bootstrap_oauth.py
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

# Add parent so we can import the proassist package's scopes
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from proassist.tools.google_auth import SCOPES

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def update_env_var(key: str, value: str) -> None:
    """Add or replace a KEY=VALUE line in .env."""
    lines = []
    found = False
    if ENV_FILE.exists():
        for raw in ENV_FILE.read_text().splitlines():
            if raw.startswith(f"{key}="):
                lines.append(f"{key}={value}")
                found = True
            else:
                lines.append(raw)
    if not found:
        lines.append(f"{key}={value}")
    ENV_FILE.write_text("\n".join(lines) + "\n")


def main() -> None:
    load_dotenv()

    client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET")
    if not (client_id and client_secret):
        print("ERROR: GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET "
              "must be set in .env first.")
        sys.exit(1)

    client_config = {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }

    print("Starting OAuth flow...")
    print("A browser window will open. Sign in with the Google account whose")
    print("Calendar + Gmail you want ProAssist to access.")
    print("If the app is unverified, click 'Advanced' → 'Go to ProAssist (unsafe)'.")
    print()

    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    if not creds.refresh_token:
        print("ERROR: No refresh token returned. Try again — make sure to use a NEW")
        print("session and accept the consent screen fully.")
        sys.exit(1)

    update_env_var("GOOGLE_OAUTH_REFRESH_TOKEN", creds.refresh_token)
    print()
    print("✓ OAuth bootstrap complete!")
    print(f"✓ Refresh token saved to {ENV_FILE}")
    print()
    print("You can now use the Calendar and Email agents.")


if __name__ == "__main__":
    main()
