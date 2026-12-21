import secrets
import hashlib
import base64
import os
from dotenv import load_dotenv
from urllib.parse import urlencode, urlparse, parse_qs
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler

load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPE = "user-read-currently-playing"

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
        "code_challenge_method": "S256",
        "code_challenge": code_challenge,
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
    
    