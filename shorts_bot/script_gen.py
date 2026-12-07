"""Have Claude write a Shorts script as JSON."""
import json, os, re
import anthropic

PROMPT = """Write a viral YouTube Shorts script (35-50 seconds spoken) in {lang} about: {topic}

Rules:
- Strong hook in the first sentence, then fast, punchy facts, end with a loop-friendly closer.
- 6-9 scenes, each 1-2 short sentences (max 22 words), conversational.
- For each scene pick an "emotion": happy, surprised, thinking or excited,
  and a "keyword": ONE or two words (can be an emoji-free noun) shown big on screen.
Return ONLY JSON:
{{"title": "<=60 chars, catchy", "description": "2 lines + hashtags",
  "tags": ["..."], "scenes": [{{"text": "...", "emotion": "happy", "keyword": "..."}}]}}"""

def generate(topic: str) -> dict:
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"),
        max_tokens=2000,
        messages=[{"role": "user", "content": PROMPT.format(
            topic=topic, lang=os.getenv("VIDEO_LANGUAGE", "English"))}],
    )
    raw = msg.content[0].text
    data = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    assert data.get("scenes"), "Geen scenes in antwoord"
    return data

DEMO = {
    "title": "3 Facts About Octopuses That Sound Fake",
    "description": "Octopus facts!\n#shorts #facts #octopus",
    "tags": ["shorts", "facts", "octopus"],
    "scenes": [
        {"text": "An octopus has three hearts. Yes, three.", "emotion": "surprised", "keyword": "3 hearts"},
        {"text": "Two pump blood to the gills, one to the body.", "emotion": "thinking", "keyword": "blood"},
        {"text": "Its blood is blue, because it uses copper instead of iron.", "emotion": "excited", "keyword": "blue blood"},
        {"text": "And when it swims fast, the main heart literally stops.", "emotion": "surprised", "keyword": "heart stops"},
        {"text": "That's why octopuses prefer crawling over swimming.", "emotion": "happy", "keyword": "crawling"},
        {"text": "Follow for more weird facts!", "emotion": "excited", "keyword": "Follow!"},
    ],
}

def topics(n=10, avoid=()):
    """Brainstorm fresh Shorts topics so the bot never runs dry."""
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"), max_tokens=1000,
        messages=[{"role": "user", "content":
            f"Niche: {os.getenv('NICHE', 'surprising science and animal facts')}. "
            f"Give {n} specific, curiosity-driven YouTube Shorts topics in {os.getenv('VIDEO_LANGUAGE', 'English')}, "
            f"not overlapping with: {list(avoid)[-30:]}. Return ONLY a JSON array of strings."}])
    return json.loads(re.search(r"\[.*\]", msg.content[0].text, re.S).group(0))
