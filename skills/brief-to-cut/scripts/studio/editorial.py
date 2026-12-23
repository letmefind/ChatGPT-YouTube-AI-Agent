"""Non-generative editorial checks. These are review cues, never viewer predictions."""
import re
import subprocess
from pathlib import Path

from . import plan
from .editor import words

BEATS = ("hook", "answer", "setup", "evidence", "turn", "consequence", "payoff")
GENERIC = re.compile(r"^(hello|hey guys|welcome|in this video|today we|let.s dive|have you ever wondered)\b", re.I)


def choose(story, options):
    """Only supplied alternatives for the same shot are eligible. No factual rewriting."""
    if not isinstance(options, list) or not 1 <= len(options) <= 5:
        raise ValueError("Provide one to five alternative lines in a JSON array")
    anchors = set(words(story["title"] + " " + story["scenes"][0]["visual"]))
    rows = []
    first = story["scenes"][0].copy()
    first.pop("phrases", None)
    for line in [first["narration"], *options]:
        plan.clean(line, 360)
        tokens = words(line)
        if not 1 <= len(tokens) <= 40:
            raise ValueError("An opening needs 1–40 words")
        cues = dict(topic=min(3, len({w for w in tokens if len(w) > 3} & anchors)),
                    concrete=int(bool(re.search(r"\d", line))), question=int("?" in line or "؟" in line),
                    concise=int(4 <= len(tokens) <= 16), preamble=-5 if GENERIC.search(line) else 0)
        rows.append(dict(line=line, score=sum(cues.values()), cues=cues))
    winner = max(range(len(rows)), key=lambda i: rows[i]["score"])
    if winner:
        first["narration"] = rows[winner]["line"]
        story = plan.validate(dict(story, scenes=[first, *story["scenes"][1:]]))
    return story, dict(selected=winner, openings=rows)


def review(story, data):
    scenes = story["scenes"]
    notes, beats, previous = [], [], []
    if GENERIC.search(scenes[0]["narration"]):
        notes.append("Cut the opening greeting. Lead with the object, conflict or finding.")
    for i, (scene, (a, b, _)) in enumerate(zip(scenes, data), 1):
        if "beat" in scene:
            beats.append(dict(shot=i, seconds=round(a, 3), beat=scene["beat"]))
        tokens = set(words(scene["narration"]))
        if len(tokens) >= 6 and any(len(tokens & t) / len(tokens | t) >= .68 for t in previous):
            notes.append(f"Shot {i} largely repeats an earlier line. Add new information.")
        previous = previous[-7:] + [tokens]
        if i > 1 and scene["visual"].casefold() == scenes[i-2]["visual"].casefold():
            notes.append(f"Shot {i} repeats the visual brief. Change scale, action or evidence.")
        if len(scene["narration"].split()) > 4*(b-a):
            notes.append(f"Check reading speed at {a:.1f}s.")
    answer = next((b["seconds"] for b in beats if b["beat"] == "answer"), None)
    if answer is not None and answer > min(15, data[-1][1]*.35):
        notes.append(f"First marked answer at {answer:.1f}s. Consider advancing the main finding.")
    if beats and len(scenes) >= 5 and not any(b["beat"] in ("turn", "consequence") for b in beats):
        notes.append("Show one changed assumption or its consequence.")
    return dict(beats=beats, first_answer_seconds=answer, notes=notes)


SIZE = 48*27


def check_frames(path, seconds, start=0, *, candidate=False):
    """Stream tiny luminance samples. For candidate clips also count decoded 24 fps frames."""
    rate = 24 if candidate else 3
    count = round(seconds*rate)
    args = ["ffmpeg", "-v", "error", "-nostdin", "-protocol_whitelist", "file",
            "-f", "matroska" if Path(path).suffix.lower() == ".webm" else "mov",
            "-ss", str(start), "-i", str(path), "-an", "-sn", "-vf",
            f"fps={rate},scale=48:27:flags=area,format=gray", "-frames:v", str(count),
            "-f", "rawvideo", "pipe:1"]
    runs = {"dark": None, "still": None}
    flags = []
    last = None
    samples = decoded = 0

    def track(key, active, when):
        if active and runs[key] is None:
            runs[key] = when
        if not active and runs[key] is not None:
            first = runs[key]
            if when-first >= (.65 if key == "dark" else 2 if candidate else 4):
                flags.append(dict(issue=key, start=round(first, 2), end=round(when, 2)))
            runs[key] = None

    with subprocess.Popen(args, stdout=subprocess.PIPE) as process:
        while True:
            frame = process.stdout.read(SIZE)
            if len(frame) != SIZE:
                break
            decoded += 1
            if (decoded-1) % (rate//3):
                continue
            t = (decoded-1)/rate
            samples += 1
            track("dark", sum(frame) < 9*SIZE, t)
            if last:
                # Small moving subjects against a blank sky or sea can leave
                # the global average nearly unchanged.
                delta = [abs(x-y) for x, y in zip(last, frame)]
                still = sum(delta) < .55*SIZE and sum(d >= 4 for d in delta) < 10
                track("still", still, t-1/3)
            last = frame
        if process.wait() or decoded < count - (0 if candidate else 1):
            raise ValueError("Clip too short or unreadable")
    for key in runs:
        track(key, False, seconds)
    return dict(samples=samples, fps=3, flags=flags)


def frame_stills(story, shots):
    """Use a supplied focal point for restrained push-ins or pull-backs on stills."""
    scenes = []
    for scene, resolved in zip(story["scenes"], shots):
        if "framing" in resolved:
            if resolved.get("video") or "camera" in resolved:
                raise ValueError("Use framing only on stills without a manual camera")
            x, y = resolved.get("pin", [.5, .5])
            framing = resolved["framing"]
            factor = {"wide": 1.08, "detail": 1.55, "pullback": 1.32}[framing]
            start, end = [x, y, 1], [x, y, factor]
            cam = end+start if framing == "pullback" else start+end
            shot = scene["shot"].copy()
            del shot["framing"]
            scene = dict(scene, shot=dict(shot, camera=cam))
        scenes.append(scene)
    return dict(story, scenes=scenes)
