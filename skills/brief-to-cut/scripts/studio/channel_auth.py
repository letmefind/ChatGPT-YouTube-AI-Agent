"""Optional Google desktop consent. No secrets in plans, arguments or review exports."""

import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import online, plan

SCOPES = ["https://www.googleapis.com/auth/youtube." + s for s in ("upload", "readonly")]
HOME = Path.home() / ".brief-to-cut"
GOOGLE = "https://oauth2.googleapis.com/token"


def private_save(path, data):
    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if HOME.is_symlink() or path.parent.is_symlink() or path.is_symlink():
        raise ValueError("Use a private local folder")
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        json.dump(data, f)
    os.replace(f.name, path)


def identify(token):
    response, _ = online.call(
        "https://youtube.googleapis.com/youtube/v3/channels?part=id,snippet&mine=true",
        {"Authorization": "Bearer " + token},
    )
    channels = response.get("items", [])
    if (
        response.get("pageInfo", {}).get("totalResults", len(channels)) != 1
        or len(channels) != 1
        or not re.fullmatch(r"UC[\w-]{22}", channels[0]["id"], re.ASCII)
    ):
        raise ValueError("Select exactly one YouTube channel and reconnect")
    return dict(id=channels[0]["id"], title=channels[0]["snippet"]["title"])


def connect(client):
    if (HOME / "youtube.json").exists():
        raise ValueError("Disconnect the saved channel before connecting another")
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        raise ValueError("Install google-auth-oauthlib first") from None
    data = plan.load(client)
    if not isinstance(data, dict) or not isinstance(data.get("installed"), dict):
        raise ValueError("Download a Desktop app client JSON from Google Cloud")
    cfg = data["installed"]
    if (
        cfg["auth_uri"]
        not in (
            "https://accounts.google.com/o/oauth2/auth",
            "https://accounts.google.com/o/oauth2/v2/auth",
        )
        or cfg["token_uri"] != GOOGLE
        or "web" in data
    ):
        raise ValueError("Use the original Desktop app JSON from Google Cloud")
    try:
        flow = InstalledAppFlow.from_client_config(data, SCOPES, autogenerate_code_verifier=True)
        cred = flow.run_local_server(
            host="127.0.0.1",
            port=0,
            timeout_seconds=300,
            authorization_prompt_message=None,
            access_type="offline",
            prompt="consent",
        )
    except Exception:
        raise ValueError(
            "Google sign-in failed. Check the desktop client and consent settings."
        ) from None
    if not cred.refresh_token:
        raise ValueError("No offline access granted. Reconnect with Google.")
    channel = identify(cred.token)
    private_save(
        HOME / "youtube.json",
        dict(
            channel=channel,
            refresh_token=cred.refresh_token,
            client_id=cfg["client_id"],
            client_secret=cfg["client_secret"],
        ),
    )
    return channel


def saved():
    path = HOME / "youtube.json"
    if HOME.is_symlink() or not path.is_file() or path.is_symlink():
        raise ValueError("Run channel connect first")
    return plan.load(path)


def access(expected):
    data = saved()
    if data["channel"]["id"] != expected:
        raise ValueError("Saved channel changed. Review the destination again.")
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
    except ImportError:
        raise ValueError("Install google-auth-oauthlib first") from None
    try:
        cred = Credentials.from_authorized_user_info(data, SCOPES)
        cred.refresh(Request())
    except Exception:
        raise ValueError(
            "Google authorization expired or failed. Check the connection and reconnect."
        ) from None
    if identify(cred.token)["id"] != expected:
        raise ValueError("Google returned a different channel. Nothing was sent.")
    if cred.refresh_token and cred.refresh_token != data["refresh_token"]:
        private_save(HOME / "youtube.json", dict(data, refresh_token=cred.refresh_token))
    return cred.token
