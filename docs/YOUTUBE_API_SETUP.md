# YouTube Data API setup (free)

1. Go to https://console.cloud.google.com and create a project called `madefrom-studio`. No billing account is needed for the YouTube Data API; if Google asks for a card, stop.
2. In **APIs & Services > Library**, enable **YouTube Data API v3** and **YouTube Analytics API**.
3. In **OAuth consent screen**, choose **External**, fill in the app name and your email, and add your own Google account under **Test users**.
4. In **Credentials > Create credentials > OAuth client ID**, choose **Desktop app**. Download the JSON and save it as `secrets/client_secret.json` in this project. The `secrets/` folder is in `.gitignore`; never commit it.
5. Run `python -m automation.cli upload <id>` once. A browser opens; sign in with the account that owns the MadeFrom channel. The token is saved to `secrets/token.json`.

Notes:

- Videos uploaded by an unverified API project may be locked as private until the project passes Google's API audit. Upload as private first, then publish from YouTube Studio if that happens.
- Default quota: 10,000 units/day. An upload costs about 1,600.
- Scheduled publishing sets `privacyStatus: private` plus `publishAt`; YouTube makes it public at that time.
- `containsSyntheticMedia: true` is sent with every upload (AI disclosure).
