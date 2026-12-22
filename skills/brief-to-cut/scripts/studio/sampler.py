"""Build a portable voice picker. It contains static audio and never handles API keys."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path

from . import voice, editor, plan


def embed(path):
    return "data:audio/mpeg;base64," + b64encode(path.read_bytes()).decode()


def write(target):
    assets = voice.GLOW.parent
    samples = {}
    languages = {}
    for code, labels in editor.LANGUAGES.items():
        languages[code] = {"name": labels["name"], "line": plan.load(editor.example(code))["scenes"][0]["narration"]}
        for choice in voice.catalog(voice.Voice(engine="kokoro", language=code)):
            name = choice["speaker"]
            sample = assets / "samples" / (name + ".mp3")
            if sample.is_file():
                samples[name] = dict(choice, language=code, audio=embed(sample))
    data = dict(languages=languages, samples=samples, music=embed(voice.GLOW),
                styles=list(voice.STYLES), emotions=voice.EMOTIONS, speakers=voice.OPENAI,
                espeak=voice.ESPEAK)
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    script = "const DATA = " + payload + ";\n" + (assets / "studio.js").read_text(encoding="utf-8")
    digest = b64encode(sha256(script.encode()).digest()).decode()
    page = (assets / "studio.html").read_text(encoding="utf-8")
    page = page.replace("{{digest}}", digest).replace("{{script}}", script)
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8", newline="\n") as out:
        out.write(page)
    return dict(studio=str(target.resolve()), samples=len(samples))
