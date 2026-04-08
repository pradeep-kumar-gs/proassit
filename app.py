"""FastAPI entry point for ProAssist."""
import os
import secrets

import uvicorn
from dotenv import load_dotenv
from fastapi import Request, Response
from google.adk.cli.fast_api import get_fast_api_app

load_dotenv()

# Directory containing the agent package
AGENT_DIR = os.path.dirname(os.path.abspath(__file__))

app = get_fast_api_app(
    agents_dir=AGENT_DIR,
    allow_origins=["*"],
    web=True,
)


# ----------------------------------------------------------------------------
# HTTP Basic Auth middleware — protects the entire app behind a single password.
# Set UI_USERNAME and UI_PASSWORD env vars; if either is missing, auth is OFF.
# ----------------------------------------------------------------------------
import base64

UI_USERNAME = os.environ.get("UI_USERNAME", "")
UI_PASSWORD = os.environ.get("UI_PASSWORD", "")
AUTH_ENABLED = bool(UI_USERNAME and UI_PASSWORD)


@app.middleware("http")
async def basic_auth_middleware(request: Request, call_next):
    if not AUTH_ENABLED:
        return await call_next(request)

    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("basic "):
        try:
            decoded = base64.b64decode(auth_header[6:]).decode("utf-8", errors="ignore")
            user, _, pw = decoded.partition(":")
            if (secrets.compare_digest(user, UI_USERNAME)
                    and secrets.compare_digest(pw, UI_PASSWORD)):
                return await call_next(request)
        except Exception:
            pass

    return Response(
        status_code=401,
        content="Authentication required",
        headers={"WWW-Authenticate": 'Basic realm="ProAssist"'},
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
