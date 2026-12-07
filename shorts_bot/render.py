"""Draws the cartoon (Pillow) frame by frame and pipes it to ffmpeg."""
import math, subprocess, random
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
def font(size):
    for p in FONT_PATHS:
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default()
F_CAP, F_KEY, F_TITLE = font(78), font(120), font(56)

PALETTES = [((255, 140, 66), (255, 80, 120)), ((70, 130, 255), (130, 80, 255)),
            ((40, 200, 150), (30, 120, 200)), ((255, 190, 60), (255, 110, 60)),
            ((160, 90, 255), (255, 90, 170))]

def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def ease_out_back(t):
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2

def background(pal, seed):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y + 4], fill=lerp(pal[0], pal[1], y / H))
    return img

def draw_bg_shapes(d, t, seed, pal):
    rnd = random.Random(seed)
    for i in range(9):
        x = rnd.randint(0, W); y0 = rnd.randint(0, H); r = rnd.randint(40, 140)
        sp = rnd.uniform(15, 45)
        y = (y0 - t * sp) % (H + 2 * r) - r
        c = lerp(pal[0], (255, 255, 255), 0.25)
        d.ellipse([x - r, y - r, x + r, y + r], outline=c, width=6)

def draw_robot(d, cx, cy, t, mouth, emotion, scale=1.0):
    s = scale
    bob = math.sin(t * 5) * 14 * s
    cy = cy + bob
    tilt = math.sin(t * 2.2) * 8
    # arms
    wave = math.sin(t * (9 if emotion == "excited" else 4))
    ay = 40 + (-90 * (1 if emotion in ("excited", "surprised") else 0)) * (0.5 + 0.5 * wave)
    for sx in (-1, 1):
        d.line([cx + sx * 190 * s, cy + 190 * s, cx + sx * 300 * s, cy + (190 + ay) * s],
               fill=(70, 80, 100), width=int(34 * s))
        d.ellipse([cx + sx * 300 * s - 30 * s, cy + (190 + ay) * s - 30 * s,
                   cx + sx * 300 * s + 30 * s, cy + (190 + ay) * s + 30 * s], fill=(255, 220, 90))
    # body
    d.rounded_rectangle([cx - 190 * s, cy + 90 * s, cx + 190 * s, cy + 420 * s], 60 * s, fill=(235, 240, 250), outline=(70, 80, 100), width=int(10 * s))
    d.rounded_rectangle([cx - 90 * s, cy + 200 * s, cx + 90 * s, cy + 290 * s], 30 * s, fill=(70, 80, 100))
    d.ellipse([cx - 22 * s, cy + 225 * s, cx + 22 * s, cy + 269 * s], fill=(255, 90, 90) if int(t * 3) % 2 else (255, 200, 90))
    # head
    hx = cx + tilt
    d.line([cx, cy + 90 * s, hx, cy - 10 * s], fill=(70, 80, 100), width=int(26 * s))
    d.rounded_rectangle([hx - 230 * s, cy - 290 * s, hx + 230 * s, cy - 20 * s], 90 * s, fill=(245, 248, 255), outline=(70, 80, 100), width=int(10 * s))
    d.line([hx, cy - 290 * s, hx, cy - 350 * s], fill=(70, 80, 100), width=int(10 * s))
    d.ellipse([hx - 24 * s, cy - 395 * s, hx + 24 * s, cy - 347 * s], fill=(255, 90, 120))
    d.rounded_rectangle([hx - 190 * s, cy - 250 * s, hx + 190 * s, cy - 60 * s], 60 * s, fill=(40, 48, 70))
    # eyes
    blink = (t % 3.2) < 0.12
    er = {"surprised": 46, "excited": 40}.get(emotion, 34) * s
    for sx in (-1, 1):
        ex, ey = hx + sx * 90 * s, cy - 175 * s
        if blink or emotion == "happy":
            d.arc([ex - er, ey - er * 0.6, ex + er, ey + er * 0.9], 200, 340, fill=(120, 240, 255), width=int(12 * s))
        else:
            d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(120, 240, 255))
            d.ellipse([ex - er * .4, ey - er * .4, ex + er * .4, ey + er * .4], fill=(255, 255, 255))
    if emotion == "thinking":
        d.line([hx + 40 * s, cy - 235 * s, hx + 140 * s, cy - 215 * s], fill=(120, 240, 255), width=int(10 * s))
    # mouth (follows volume)
    mh = (8 + mouth * 46) * s
    d.rounded_rectangle([hx - 60 * s, cy - 105 * s - mh / 2 + 10 * s, hx + 60 * s, cy - 105 * s + mh / 2 + 10 * s],
                        int(min(mh / 2, 30 * s)), fill=(255, 130, 150))

def text_center(d, xy, text, fnt, fill, stroke=10):
    d.text(xy, text, font=fnt, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=(20, 20, 40))

def wrap_words(words, d, fnt, maxw):
    lines, cur = [], []
    for i, w in enumerate(words):
        test = " ".join(x for _, x in cur + [(i, w)])
        if d.textlength(test, font=fnt) > maxw and cur:
            lines.append(cur); cur = []
        cur.append((i, w))
    if cur: lines.append(cur)
    return lines

def draw_caption(d, words, t_local, y):
    """Shows 4 words at a time, current word in yellow."""
    cur = 0
    for i, (w, s, e) in enumerate(words):
        if t_local >= s: cur = i
    group = cur // 4
    chunk = words[group * 4: group * 4 + 4]
    if not chunk: return
    texts = [c[0] for c in chunk]
    lines = wrap_words(texts, d, F_CAP, W - 160)
    ly = y - (len(lines) - 1) * 50
    for line in lines:
        total = " ".join(w for _, w in line)
        x = W / 2 - d.textlength(total, font=F_CAP) / 2
        for i, w in line:
            active = group * 4 + i == cur
            d.text((x, ly), w, font=F_CAP, fill=(255, 235, 60) if active else (255, 255, 255),
                   anchor="lm", stroke_width=10, stroke_fill=(20, 20, 40))
            x += d.textlength(w + " ", font=F_CAP)
        ly += 100

def render(scenes, env, audio_path, out_path, title=""):
    """scenes: [{start,end,words,emotion,keyword}]; env: volume per frame."""
    total = scenes[-1]["end"] + 0.4
    nframes = int(total * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio_path,
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-af", "apad", "-c:a", "aac", "-b:a", "160k", "-t", f"{nframes / FPS:.3f}", "-movflags", "+faststart", out_path],
                          stdin=subprocess.PIPE)
    bgs = {}
    for f in range(nframes):
        t = f / FPS
        idx = next((i for i, s in enumerate(scenes) if t < s["end"]), len(scenes) - 1)
        sc = scenes[idx]; tl = t - sc["start"]
        pal = PALETTES[idx % len(PALETTES)]
        if idx not in bgs: bgs[idx] = background(pal, idx)
        img = bgs[idx].copy(); d = ImageDraw.Draw(img)
        draw_bg_shapes(d, t, idx, pal)
        # title at the top of the first scene
        if idx == 0 and title and tl < 2.5:
            text_center(d, (W / 2, 150), title[:34], F_TITLE, (255, 255, 255), 8)
        # keyword pop-in
        if sc.get("keyword"):
            k = min(1, tl / 0.35)
            sz = max(10, int(120 * max(0.01, ease_out_back(k))))
            text_center(d, (W / 2, 330), sc["keyword"], font(sz), (255, 255, 255), 12)
        # robot (jumps on scene change)
        jump = max(0, 1 - tl / 0.4) * 60
        m = env[f] if f < len(env) else 0
        draw_robot(d, W / 2, 900 - jump, t, m, sc["emotion"], 1.05)
        draw_caption(d, sc["words"], tl, 1560)
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
