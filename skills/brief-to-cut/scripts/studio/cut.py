"""Validate and render directed shots. Scene metadata stays inert, including filenames."""
from pathlib import Path
import re
import shutil
import subprocess

from . import audio, plan

HERE = Path(__file__).resolve().parent
STILLS = (".jpg", ".jpeg", ".png")
CLIPS = (".mp4", ".mov", ".webm")
KINDS = {"media", "map", "chart", "document", "stock", "type"}
COMMON = {"kind", "label", "title", "detail", "credit", "source", "transition", "align"}
SPECIFIC = {
    "media": {"file", "camera", "start", "pin", "zoom", "delay"},
    "map": {"file", "camera", "bounds", "route", "places", "via"},
    "document": {"file", "camera", "highlight"},
    "chart": {"points", "prefix", "suffix", "range"},
    "type": set(), "stock": set()
}


def numeric(value, low=-1e12, high=1e12):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"Expected a number in {low}..{high}")
    return value


def vector(values, size, low=0, high=1):
    if not isinstance(values, list) or len(values) != size:
        raise ValueError(f"Expected {size} coordinates")
    return [numeric(n, low, high) for n in values]


def validate(s, sources):
    if not isinstance(s, dict) or s.get("kind") not in KINDS:
        raise ValueError("Choose a shot kind from " + ", ".join(sorted(KINDS)))
    kind = s["kind"]
    if s.keys() - COMMON - SPECIFIC[kind]:
        raise ValueError("Unexpected shot fields for " + kind)
    for k in ("label", "title", "detail", "credit", "prefix", "suffix"):
        if k in s:
            plan.clean(s[k], 120 if k == "credit" else 68)
    if s.get("align", "left") not in ("left", "right", "center"):
        raise ValueError("Unknown text alignment")
    if s.get("transition", "cut") not in ("cut", "wipe", "fade"):
        raise ValueError("Choose cut, wipe or fade")
    if "file" in s:
        if not isinstance(s["file"], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,88}", s["file"]):
            raise ValueError("Use simple local media filenames")
        if Path(s["file"]).suffix.lower() not in STILLS + (CLIPS if kind == "media" else ()):
            raise ValueError("Unsupported shot file")
    if "camera" in s:
        cam = vector(s["camera"], 6, 0, 10)
        for i in [0, 3]:
            vector(cam[i:i+2], 2)
            numeric(cam[i+2], 1, 10)
    if "pin" in s:
        vector(s["pin"], 2)
    if "delay" in s:
        numeric(s["delay"], 0, 60)
    if "zoom" in s:
        numeric(s["zoom"], 1, 3)
    if "start" in s:
        numeric(s["start"], 0, 86400)
    if "source" in s or kind in ("chart", "document", "map", "stock"):
        if type(s.get("source")) is not int or not 1 <= s["source"] <= len(sources):
            raise ValueError("Identify a source by its 1-based position in sources")
    if kind in ("type", "stock", "chart") and not s.get("title"):
        raise ValueError("Provide the on-screen title")
    if kind == "document":
        x, y, w, h = vector(s.get("highlight"), 4)
        if not w*h or x+w > 1 or y+h > 1:
            raise ValueError("Highlight must be inside the document")
    if kind == "map":
        left, bottom, right, top = vector(s.get("bounds"), 4, -180, 180)
        if not (left < right and -90 <= bottom < top <= 90):
            raise ValueError("Use west, south, east, north in degrees")
        for key in ("route", "places", "via"):
            rows = s.get(key, [])
            if not isinstance(rows, list) or len(rows) > 200 or (key == "route" and len(rows) < 2):
                raise ValueError("Use a route with two or more points and optional places or via")
            for row in rows:
                if key == "places":
                    if not isinstance(row, list) or len(row) != 3:
                        raise ValueError("A place needs longitude, latitude and name")
                    plan.clean(row[2], 40)
                    row = row[:2]
                lon, lat = vector(row, 2, -180, 180)
                numeric(lon, left, right)
                numeric(lat, bottom, top)
    if kind == "chart":
        pts = s.get("points", [])
        if not isinstance(pts, list) or not 2 <= len(pts) <= 12:
            raise ValueError("Provide 2–12 ordered chart points")
        lo, hi = vector(s.get("range"), 2, -1e12, 1e12)
        if lo >= hi:
            raise ValueError("Provide an increasing vertical range")
        for row in pts:
            if not isinstance(row, list) or len(row) != 2:
                raise ValueError("Expected a label and a number")
            plan.clean(row[0], 24)
            numeric(row[1], lo, hi)


def resolve(story, assets):
    resolved = []
    for i, scene in enumerate(story["scenes"], 1):
        shot = scene.get("shot", {"kind": "media"}).copy()
        validate(shot, story["sources"])
        if shot["kind"] in ("media", "map", "document"):
            if not assets:
                raise ValueError(f"Shot {i} needs --assets with approved local media")
            exts = STILLS + (CLIPS if shot["kind"] == "media" else ())
            names = [shot["file"]] if "file" in shot else [f"{i:02}{ext}" for ext in exts]
            paths = [assets / name for name in names if (assets / name).exists()]
            if len(paths) != 1 or paths[0].is_symlink() or not paths[0].is_file():
                raise ValueError(f"Provide exactly one local file for shot {i}: " + " or ".join(names))
            path = paths[0].resolve(strict=True)
            if path.parent != assets.resolve():
                raise ValueError("Media must stay in the approved folder")
            shot["path"] = str(path)
            shot["video"] = path.suffix.lower() in CLIPS
            if shot["video"] and ("camera" in shot or "pin" in shot):
                raise ValueError("Use camera and pin on still images only")
            if not shot["video"] and ("start" in shot or "zoom" in shot):
                raise ValueError("Use start and zoom only on a video")
        resolved.append(shot)
    if all(s["kind"] == "type" for s in resolved):
        raise ValueError("Add visual evidence before rendering a text-only storyboard")
    return resolved


def preflight():
    if not shutil.which("node"):
        raise ValueError("Install Node.js and run npm ci in skills/brief-to-cut/scripts for directed cuts")
    check = subprocess.run(["node", "-e", "require('@napi-rs/canvas')"], cwd=HERE,
                           capture_output=True, timeout=15)
    if check.returncode:
        raise ValueError("Run npm ci in skills/brief-to-cut/scripts for directed cuts")


def report(shots, data):
    kinds = ["video" if s.get("video") else s["kind"] for s in shots]
    issues = []
    if len(set(kinds)) < 2:
        issues.append("One shot type throughout. Check for visual repetition.")
    for i, (s, (a, b, _)) in enumerate(zip(shots, data), 1):
        if b-a > 9:
            issues.append(f"Shot {i} exceeds 9 seconds. Check pacing.")
        if "path" in s and not s.get("credit"):
            issues.append(f"Shot {i} requires a media credit or rights check.")
    return dict(shot_types=kinds, review_notes=issues,
                sources_by_shot={str(i): s["source"] for i, s in enumerate(shots, 1) if "source" in s})


def dimensions(story):
    return (1080, 1920) if story["format"] == "short" else (1920, 1080)


def render(stage, work, story, shots, data, lines, cfg, music):
    width, height = dimensions(story)
    frames = [round((b-a)*24) for a, b, _ in data]
    if any(s.get("delay", 0) >= n/24 for s, n in zip(shots, frames)):
        raise ValueError("Text delay exceeds shot duration")
    plan.dump(work / "cut.json", dict(width=width, height=height, shots=shots, frames=frames,
              lines=lines, direction=story["direction"], cover=story["thumbnail"], lang=story["language"]))
    dry = stage / "narration.wav" if cfg.engine != "none" else work / "silence.wav"
    track = work / "stereo.wav"
    audio.stem(data, dry)
    if cfg.music == "score":
        from .score import compose
        music = work / "score.wav"
        compose(music, data, shots, story["direction"]["pace"])
    if cfg.engine != "none" or music:
        audio.mix(work, dry, data[-1][1], cfg, music, track)
    else:
        track = dry
    encoder = ["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
               "-video_size", f"{width}x{height}", "-r", "24", "-i", "pipe:0", "-i", str(track),
               "-c:v", "libx264", "-threads", "5", "-preset", "veryfast", "-crf", "17",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
               str(stage / "video.mp4")]
    if story["direction"]["captions"] == "sidecar":
        language = dict(en="eng",de="deu",fr="fra",pt="por",es="spa",ar="ara",fa="fas",sv="swe")
        index = encoder.index("-c:v")
        encoder[index:index] = ["-f", "srt", "-i", str(stage / "captions.srt"),
                                "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:s", "mov_text",
                                "-metadata:s:s:0", "language=" + language[story["language"]],
                                "-disposition:s:0", "0"]
    with subprocess.Popen(["node", str(HERE / "cut.cjs")], cwd=work, stdout=subprocess.PIPE) as pipe:
        try:
            run = subprocess.run(encoder, stdin=pipe.stdout, timeout=max(180, sum(frames)//2))
            if pipe.wait(timeout=20) or run.returncode:
                raise ValueError("Directed render failed. Check source lengths and shot media.")
        finally:
            if pipe.poll() is None:
                pipe.kill()
    shutil.copyfile(work / "thumbnail.jpg", stage / "thumbnail.jpg")
