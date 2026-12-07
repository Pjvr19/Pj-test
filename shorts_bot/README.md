# Animated YouTube Shorts bot

Onderwerp → Claude schrijft script → gratis stem (edge-tts) → cartoon-robot met
mondbeweging + woord-voor-woord ondertitels (1080×1920) → automatische upload naar YouTube.

## Setup
```bash
cd shorts_bot
pip install -r requirements.txt     # ffmpeg moet geïnstalleerd zijn
cp .env.example .env                # vul ANTHROPIC_API_KEY in
python bot.py make --demo           # test: out/demo.mp4 (zonder API-key)
python bot.py make "Why the sky is blue"
```

## Automatisch uploaden
1. Google Cloud Console → nieuw project → *YouTube Data API v3* aanzetten.
2. OAuth client ID (type **Desktop app**) maken, downloaden als `shorts_bot/client_secret.json`.
3. Eerste `python bot.py post` opent één keer een browser voor login; daarna wordt `token.json` hergebruikt.
4. Zet onderwerpen in `topics.txt`, dan:
   - `python bot.py post` – één video maken + uploaden
   - `python bot.py run` – blijft draaien en post op `UPLOAD_TIMES` (of zet `post` in cron / een GitHub Action)

Let op: uploads van een nieuw, niet-geverifieerd API-project staan standaard op **private**
(YouTube-regel). Laat je project auditen of zet `PRIVACY=private` en publiceer handmatig.
Nederlandse video's: `VIDEO_LANGUAGE=Dutch`, `TTS_VOICE=nl-NL-FennaNeural`.
