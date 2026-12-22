import secrets
import hashlib
import base64
import os
import json
from dotenv import load_dotenv
from urllib.parse import urlencode, urlparse, parse_qs
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
import httpx
from pathlib import Path

load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPE = "user-read-currently-playing"
TOKEN_URL = "https://accounts.spotify.com/api/token"
TOKEN_FILE = Path("./tokens.json")
PLAYING_URL = "https://api.spotify.com/v1/me/player/currently-playing"

def make_verifier() -> str:
    return secrets.token_urlsafe(64)

def make_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

def make_state() -> str:
    return secrets.token_urlsafe(16)

def build_login_url(state: str, code_challenge: str) -> str:
    base_url = "https://accounts.spotify.com/authorize"
    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "state": state,
        "scope": SCOPE,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    full_url = f"{base_url}?{urlencode(params)}"
    return full_url

class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/callback": 
            self.send_response(404)
            self.end_headers()
            return
        params = parse_qs(parsed.query)
        code = params.get("code", [None])[0]
        state = params.get("state", [None])[0]
        error = params.get("error", [None])[0]
        self.server.auth_result = {
            "code": code,
            "state": state,
            "error": error,
        }
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        if error:
            message = "<h1>Authorization cancelled.</h1><p>You can close this tab</p>"
        else:
            message = "<h1>Success!</h1><p>You can close this tab and return to the app.</p>"
        self.wfile.write(message.encode("utf-8"))

def exchange_code_for_token(code: str, verifier: str) -> dict:
    payload = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "code_verifier": verifier,
    }
    with httpx.Client() as client:
        response = client.post(
            TOKEN_URL,
            data=payload,
        )
        response.raise_for_status()
        return response.json()

def refreshing_token(refresh_token):
    with httpx.Client() as client:
        response = client.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": CLIENT_ID
            }
        )
        response.raise_for_status()
        return response.json()

def save_tokens(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

def load_tokens(path: Path) -> dict | None:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def get_currently_playing_track(access_token):
    with httpx.Client() as client:
        response = client.get(
            PLAYING_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        return response

if __name__ == "__main__":
    verifier = make_verifier()
    challenge = make_challenge(verifier)
    state = make_state()
    login_url = build_login_url(state, challenge)
    server = HTTPServer(("127.0.0.1", 8888), CallbackHandler)
    server.timeout = 60
    server.auth_result = None
    webbrowser.open(login_url)
    try:
        server.handle_request()
    finally:
        server.server_close()
    result = server.auth_result
    if result is None:
        raise RuntimeError("Login timed out or no callback was received.")
    if result["error"] is not None:
        raise RuntimeError(f"Spotify authorization failed: {result['error']}")
    if result["state"] != state:
        raise RuntimeError("State mismatch! Possible CSRF attack.")
    if result["code"] is None:
        raise RuntimeError("No Authorization code returned by Spotify.")
    tokens = exchange_code_for_token(result["code"], verifier)
    expires_in = tokens["expires_in"]
    refresh_token = tokens["refresh_token"]
    save_tokens(TOKEN_FILE, tokens)
    saved = load_tokens(TOKEN_FILE)
    if saved:
        print("Loaded refresh token:", list(saved.keys()))
    response = get_currently_playing_track(tokens["access_token"])
    print(response.status_code)
    print(response.text)
