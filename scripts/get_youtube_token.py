"""Run ONCE on your own PC to let the cloud pipeline upload to your channel.

1. Google Cloud Console -> new project -> enable "YouTube Data API v3".
2. OAuth consent screen: External, add your Gmail as a Test user, then "Publish app" (so the token doesn't expire in 7 days).
3. Credentials -> Create OAuth client ID -> Desktop app -> download JSON as client_secret.json next to this file.
4. pip install google-auth-oauthlib  then  python scripts/get_youtube_token.py
5. Sign in with the account that owns the MadeFrom channel and pick the MadeFrom channel.
6. Copy the three printed values into GitHub -> repo Settings -> Secrets and variables -> Actions -> New repository secret.
   Never paste them into a chat or commit them.
"""
import json
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

p = Path(__file__).with_name("client_secret.json")
flow = InstalledAppFlow.from_client_secrets_file(str(p), scopes=[
    "https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"])
creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
info = json.loads(p.read_text())["installed"]
print("\nAdd these as GitHub repository secrets (keep them private):\n")
print("YT_CLIENT_ID     =", info["client_id"])
print("YT_CLIENT_SECRET =", info["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
