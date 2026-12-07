"""Voice-over per scène via edge-tts (gratis) met woordtiming; fallback op espeak-ng."""
import asyncio, os, shutil, subprocess, wave
import edge_tts

def _dur(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", path])
    return float(out)

def _estimate(text, dur):
    words = text.split()
    total = sum(len(w) + 1 for w in words)
    t, res = 0.0, []
    for w in words:
        d = dur * (len(w) + 1) / total
        res.append((w, t, t + d)); t += d
    return res

async def _edge(text, voice, out):
    words = []
    comm = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    with open(out, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append((ch["text"], s, s + ch["duration"] / 1e7))
    return words

def synth(text, voice, out_wav):
    """Schrijft 24k mono wav, geeft [(woord, start, eind)] terug."""
    tmp = out_wav + ".src"
    words = None
    try:
        words = asyncio.run(_edge(text, voice, tmp))
        if os.path.getsize(tmp) < 1000: raise RuntimeError("lege audio")
    except Exception as e:
        print(f"  edge-tts faalde ({e.__class__.__name__}), fallback")
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        if exe:
            subprocess.run([exe, "-s", "165", "-w", tmp, text], check=True)
        elif os.getenv("TTS_ALLOW_SILENT") == "1":  # alleen om de animatie te testen
            secs = max(1.5, len(text.split()) * 0.38)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            f"sine=f=180:d={secs}", "-af", "tremolo=f=5:d=0.9", "-f", "wav", tmp], check=True)
        else:
            raise RuntimeError("Geen TTS beschikbaar (edge-tts heeft internet nodig)")
        words = None
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-ar", "24000", "-ac", "1", out_wav], check=True)
    os.remove(tmp)
    d = _dur(out_wav)
    if not words or words[-1][2] > d + 0.5 or len(words) < len(text.split()) // 2:
        words = _estimate(text, d)
    return words, d

def envelope(wav_path, fps):
    """Volume per videoframe 0..1 (voor mondbeweging)."""
    with wave.open(wav_path) as w:
        n, sr = w.getnframes(), w.getframerate()
        import array
        a = array.array("h"); a.frombytes(w.readframes(n))
    step = sr // fps
    env = []
    for i in range(0, len(a), step):
        chunk = a[i:i + step]
        env.append((sum(x * x for x in chunk) / max(1, len(chunk))) ** 0.5)
    m = max(env) or 1
    return [min(1.0, e / (m * 0.6)) for e in env]
