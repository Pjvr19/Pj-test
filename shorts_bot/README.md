# Animated YouTube Shorts bot

Topic -> Claude writes the script -> free voice (edge-tts) -> cartoon robot with lip-sync
and word-by-word captions (1080x1920) -> automatic YouTube upload. Fully English by default.

## Setup
```bash
cd shorts_bot
pip install -r requirements.txt      # ffmpeg must be installed
cp .env.example .env                 # add ANTHROPIC_API_KEY
python bot.py make --demo            # test render -> out/demo.mp4 (no API key needed)
python bot.py make "Why the sky is blue"
```

## Automatic uploading
1. Google Cloud Console -> new project -> enable **YouTube Data API v3**.
2. Create an OAuth client ID (**Desktop app**), download it as `shorts_bot/client_secret.json`.
3. Run `python bot.py post` once: a browser opens for login, then `token.json` is reused.
4. Commands:
   - `python bot.py post` - make + upload one video (brainstorms topics itself when `topics.txt` is used up)
   - `python bot.py run` - stay running, post at `UPLOAD_TIMES`

### Run in the cloud (GitHub Actions)
`.github/workflows/shorts.yml` posts twice a day. Add repo secrets `ANTHROPIC_API_KEY`,
`YT_CLIENT_SECRET` (contents of client_secret.json) and `YT_TOKEN_JSON` (contents of token.json after step 3).

Note: new unaudited API projects can only upload as **private**. Request an audit
or publish manually. Speech needs internet access to Microsoft's edge-tts service.
