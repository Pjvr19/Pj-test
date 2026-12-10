"""YouTube Shorts bot: topic -> script -> voice -> animation -> upload.

  python bot.py make "onderwerp"        # make the video only
  python bot.py make --demo             # demo, no API key needed
  python bot.py post                    # next topic (auto-brainstormed if the list is empty), make + upload
  python bot.py batch 7                 # pre-make 7 videos (saved in out/, queued for upload)
  python bot.py run                     # keep running and post at UPLOAD_TIMES

Every video is saved automatically in out/ and logged in out/library.json
(status: pending / uploaded + URL). Failed uploads are retried on the next post.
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
    # join audio with pauses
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
    print("  rendering..."); render.render(scenes, env, full, path, data["title"])
    json.dump(data, open(os.path.join(OUT, f"{name}.json"), "w"), indent=2, ensure_ascii=False)
    return path

LIB = os.path.join(OUT, "library.json")
def lib_load(): return json.load(open(LIB)) if os.path.exists(LIB) else []
def lib_save(items): json.dump(items, open(LIB, "w"), indent=2, ensure_ascii=False)
def lib_add(path, data, topic):
    items = lib_load()
    items.append({"file": os.path.basename(path), "title": data["title"], "topic": topic,
                  "created": datetime.datetime.now().isoformat(timespec="seconds"), "status": "pending", "url": None})
    lib_save(items)

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "video"

def next_topic():
    done = set(open(DONE).read().splitlines()) if os.path.exists(DONE) else set()
    todo = [t.strip() for t in open(TOPICS) if t.strip() and not t.startswith("#") and t.strip() not in done]
    return random.choice(todo) if todo else None

def make_new(topic=None):
    topic = topic or next_topic()
    if not topic:
        done = open(DONE).read().splitlines() if os.path.exists(DONE) else []
        fresh = [t for t in script_gen.topics(10, done) if t not in done]
        with open(TOPICS, "a") as f: f.write("\n" + "\n".join(fresh) + "\n")
        topic = next_topic()
    print(f"Topic: {topic}")
    data = script_gen.generate(topic)
    path = make_video(data, f"{datetime.date.today()}-{slug(topic)}")
    open(DONE, "a").write(topic + "\n")
    lib_add(path, data, topic)
    return path

def post_one():
    """Upload the oldest pending video; make a new one first if none are queued."""
    import upload
    items = lib_load()
    if not any(i["status"] == "pending" for i in items):
        make_new(); items = lib_load()
    item = next(i for i in items if i["status"] == "pending")
    path = os.path.join(OUT, item["file"])
    data = json.load(open(path[:-4] + ".json"))
    item["url"] = upload.upload(path, data["title"], data["description"], data.get("tags", []), os.getenv("PRIVACY", "private"))
    item["status"] = "uploaded"; lib_save(items)
    print("Uploaded:", item["url"])

def batch(n):
    for i in range(n):
        print(f"--- video {i+1}/{n}"); print("Saved:", make_new())

def run_forever():
    times = [t.strip() for t in os.getenv("UPLOAD_TIMES", "09:00").split(",")]
    print("Bot running, uploads at", times); last = None
    while True:
        now = datetime.datetime.now(); key = now.strftime("%Y-%m-%d %H:%M")
        if now.strftime("%H:%M") in times and key != last:
            last = key
            try: post_one()
            except Exception as e: print("ERROR:", e)
        time.sleep(20)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["make", "post", "run", "batch"])
    ap.add_argument("topic", nargs="?")  # topic, or count for batch; ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.cmd == "make":
        data = script_gen.DEMO if a.demo else script_gen.generate(a.topic or sys.exit("give a topic or --demo"))
        name = "demo" if a.demo else slug(a.topic)
        path = make_video(data, name)
        if not a.demo: lib_add(path, data, a.topic)
        print("Done:", path)
    elif a.cmd == "post": post_one()
    elif a.cmd == "batch": batch(int(a.topic or 7))
    else: run_forever()
