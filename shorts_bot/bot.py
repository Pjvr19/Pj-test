"""YouTube Shorts bot: topic -> script -> stem -> animatie -> upload.

  python bot.py make "onderwerp"        # maakt alleen de video
  python bot.py make --demo             # demo zonder API-key
  python bot.py post                    # pakt volgend onderwerp uit topics.txt, maakt + uploadt
  python bot.py run                     # blijft draaien en post op UPLOAD_TIMES
"""
import argparse, json, os, re, sys, time, datetime, random, tempfile
from dotenv import load_dotenv
HERE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(HERE, ".env"))
import script_gen, tts, render

OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
TOPICS, DONE = os.path.join(HERE, "topics.txt"), os.path.join(HERE, "done.txt")

def make_video(data, name):
    voice = os.getenv("TTS_VOICE", "en-US-GuyNeural")
    tmp = tempfile.mkdtemp(); scenes, wavs, t0 = [], [], 0.3
    for i, sc in enumerate(data["scenes"]):
        wav = os.path.join(tmp, f"s{i}.wav"); print(f"  voice {i+1}/{len(data['scenes'])}")
        words, dur = tts.synth(sc["text"], voice, wav)
        scenes.append({"start": t0, "end": t0 + dur + 0.25, "words": words,
                       "emotion": sc.get("emotion", "happy"), "keyword": sc.get("keyword", "")})
        wavs.append((wav, dur)); t0 += dur + 0.25
    # audio samenvoegen met stiltes
    import subprocess
    inputs, filt = [], []
    for i, (w, d) in enumerate(wavs):
        inputs += ["-i", w]; filt.append(f"[{i}:a]apad=pad_dur=0.25[a{i}]")
    cat = "".join(f"[a{i}]" for i in range(len(wavs)))
    full = os.path.join(tmp, "full.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex",
                    ";".join(filt) + f";{cat}concat=n={len(wavs)}:v=0:a=1,adelay=300|300[o]", "-map", "[o]", full], check=True)
    env = tts.envelope(full, render.FPS)
    path = os.path.join(OUT, f"{name}.mp4")
    print("  renderen..."); render.render(scenes, env, full, path, data["title"])
    json.dump(data, open(os.path.join(OUT, f"{name}.json"), "w"), indent=2, ensure_ascii=False)
    return path

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "video"

def next_topic():
    done = set(open(DONE).read().splitlines()) if os.path.exists(DONE) else set()
    todo = [t.strip() for t in open(TOPICS) if t.strip() and not t.startswith("#") and t.strip() not in done]
    return random.choice(todo) if todo else None

def post_one():
    topic = next_topic()
    if not topic: print("topics.txt is leeg - voeg onderwerpen toe."); return
    print(f"Onderwerp: {topic}")
    data = script_gen.generate(topic)
    path = make_video(data, f"{datetime.date.today()}-{slug(topic)}")
    import upload
    url = upload.upload(path, data["title"], data["description"], data.get("tags", []), os.getenv("PRIVACY", "private"))
    open(DONE, "a").write(topic + "\n"); print("Geüpload:", url)

def run_forever():
    times = [t.strip() for t in os.getenv("UPLOAD_TIMES", "09:00").split(",")]
    print("Bot draait, uploadt om", times); last = None
    while True:
        now = datetime.datetime.now(); key = now.strftime("%Y-%m-%d %H:%M")
        if now.strftime("%H:%M") in times and key != last:
            last = key
            try: post_one()
            except Exception as e: print("FOUT:", e)
        time.sleep(20)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["make", "post", "run"])
    ap.add_argument("topic", nargs="?"); ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.cmd == "make":
        data = script_gen.DEMO if a.demo else script_gen.generate(a.topic or sys.exit("geef een onderwerp of --demo"))
        print("Klaar:", make_video(data, "demo" if a.demo else slug(a.topic)))
    elif a.cmd == "post": post_one()
    else: run_forever()
