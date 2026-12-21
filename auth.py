import secrets
import hashlib
import base64
import os
from dotenv import load_dotenv
from urllib.parse import urlencode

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

if __name__ == "__main__":
    verifier = make_verifier()
    challenge = make_challenge(verifier)
    state = make_state()
    login_url = build_login_url(state, challenge)
    print(login_url)