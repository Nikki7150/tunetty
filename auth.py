import secrets
import hashlib
import base64
import os
from dotenv import load_dotenv

load_dotenv()
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
REDIRECT_URI = "http://127.0.0.1:8888/callback"
SCOPE = "user-read-currently-playing"

def make_verifier() -> str:
    return secrets.token_urlsafe(64)

def make_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

if __name__ == "__main__":
    verifier = make_verifier()
    challenge = make_challenge(verifier)
    print(verifier, len(verifier))
    print(challenge)