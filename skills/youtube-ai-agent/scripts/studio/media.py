"""Build a video from timed shots using FFmpeg, libass and optional local speech."""
import math
import os
import shutil
import subprocess

from . import online


def execute(args, cwd):
    env = dict(os.environ, XDG_CACHE_HOME=str(cwd / ".cache"))
    result = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, errors="replace", timeout=600)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed: {result.stderr[-700:]}")
    return result.stdout.strip()


def ff(cwd, *args):
    execute(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *map(str, args)], cwd)


def dimensions(plan):
    return (720, 1280) if plan["format"] == "short" else (1280, 720)


def timing(plan, voice, assets, work):
    start = 0
    data = []
    for i, scene in enumerate(plan["scenes"], 1):
        text = scene["narration"]
        sound = None
        if voice == "files":
            sound = (assets / f"{i:02}.wav").resolve(strict=True)
        elif voice == "elevenlabs":
            sound = work / f"{i}.mp3"
            online.speak(text, plan["language"], sound)
        elif voice == "say":
            if plan["language"] != "en":
                raise ValueError("Use Persian recordings or espeak-ng for Persian narration")
            sound = work / f"{i}.aiff"
            (work / "line.txt").write_text(text, encoding="utf-8")
            execute(["say", "-v", "Samantha", "-o", str(sound), "-f", "line.txt"], work)
        elif voice == "espeak":
            sound = work / f"{i}.wav"
            (work / "line.txt").write_text(text, encoding="utf-8")
            execute(["espeak-ng", "-v", plan["language"], "-s", "152",
                     "-f", "line.txt", "-w", str(sound)], work)
        if sound:
            info = execute(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                            "-f", sound.suffix[1:], "-show_entries", "format=duration",
                            "-of", "csv=p=0", str(sound)], work)
            if info in ("", "N/A") or not .1 < float(info) <= 180:
                raise ValueError("No usable narration. Try --voice files or --voice none.")
            length = float(info) + .45
        else:
            length = max(3.0, len(text.split()) / 2.45 + .4)
        # Whole video frames keep the scene boundaries and subtitle clock aligned.
        length = math.ceil(length * 24) / 24
        data.append((start, start + length, sound))
        start += length
    if plan["format"] == "short" and start > 180:
        raise ValueError("Over 180 seconds. Trim the narration or choose wide.")
    return data


def captions(plan, data):
    cues = []
    for scene, (a, b, _) in zip(plan["scenes"], data):
        tokens = scene["narration"].split()
        group = math.ceil(len(tokens) / math.ceil(len(tokens) / 8))
        for i in range(0, len(tokens), group):
            scale = (b-a) / len(tokens)
            cues.append((a+i*scale, min(b, a+(i+group)*scale), " ".join(tokens[i:i+group])))
    return cues


def color(hexcode):
    return "&H" + hexcode[4:6] + hexcode[2:4] + hexcode[:2] + "&"


def clock(t):
    s, cs = divmod(round(t * 100), 100)
    return f"{s//3600}:{s//60%60:02}:{s%60:02}.{cs:02}"


def overlay(w, h, lang, index, count, heading, duration, lines, photo, cover=False):
    """Render type, geometric shapes and timing cues at the final canvas size."""
    tall = h > w
    font = "DejaVu Sans" if lang == "fa" and os.name != "nt" else "Arial"
    ink, paper, accent = "101825", "F4F4EF", "D6FA61"
    events = [f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Base,{font},42,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]

    def add(tags, value, start=0, end=duration, layer=0):
        events.append(f"Dialogue: {layer},{clock(start)},{clock(end)},Base,,0,0,0,,"
                      + "{" + tags + "}" + value)

    def label(x, y, value, size, width, tint, a=0, b=duration, animate=False):
        items = value.replace("\\", " ").replace("{", "(").replace("}", ")").split()
        value = " ".join(items)
        size = min(size, int(width / (.59 * max(map(len, items), default=1))),
                   int(width * (2.65 if len(value) < 70 else 3.4) / max(1, .56 * len(value))))
        rows = [""]
        for word in items:
            if rows[-1] and len(rows[-1] + " " + word) * size * .56 > width:
                rows.append("")
            rows[-1] = (rows[-1] + " " + word).strip()
        motion = rf"\move({x},{y+18},{x},{y},0,320)\fad(150,0)" if animate else rf"\pos({x},{y})"
        add(rf"\q2{motion}\fs{size}\c{color(tint)}", r"\N".join(rows), a, b, 2)

    def shape(x, y, path, tint, extra=""):
        add(rf"\an7\pos({x},{y})\p1\c{color(tint)}{extra}", path)

    def box(x, y, width, height, tint, extra=""):
        shape(x, y, f"m 0 0 l {width} 0 {width} {height} 0 {height} 0 0", tint, extra)

    def disc(x, y, r, tint):
        k = round(.5523*r)
        path = (f"m {r} 0 b {r+k} 0 {2*r} {r-k} {2*r} {r} "
                f"b {2*r} {r+k} {r+k} {2*r} {r} {2*r} "
                f"b {r-k} {2*r} 0 {r+k} 0 {r} b 0 {r-k} {r-k} 0 {r} 0")
        shape(x-r, y-r, path, tint)

    x, y = (360, 613) if tall else (938, 305)
    if not photo:
        # A shifting set of eccentric concentric rings, with a moving satellite.
        for j in range(9):
            radius = 218 - 20*j
            cx = x + round(j*8 * math.cos(index*1.6))
            cy = y + round(j*8 * math.sin(index*1.6))
            disc(cx, cy, radius, "698BFE" if j % 3 else "B4C7FF")
            disc(cx, cy, radius-3, ink)
        disc(cx, cy, 47, accent)
        if not cover:
            add(rf"\an7\pos({x-14},{y-230})\org({x},{y})\p1\c{color(paper)}"
                + rf"\t(0,{int(duration*1000)},\frz-200)", "m 0 0 l 28 0 28 28 0 28 0 0", layer=1)
    if not cover:
        box(50, 61, 43, 9, accent)
        label(162, 65, f"{index:02} / {count:02}", 25, 120, paper)
        box(50, h-66, w-100, 5, "374356")
        box(50, h-66, w-100, 5, accent,
            rf"\fscx{100*(index-1)/count:.2f}\t(0,{int(duration*1000)},\fscx{100*index/count:.2f})")
    if cover:
        box(65, 110, 82, 15, accent)
        label(355, 362, heading, 114, 615, paper)
    else:
        label(360 if tall else 362, 232 if tall else 307, heading, 73 if tall else 80,
              600, paper, animate=True)
        for a, b, text in lines:
            label(w//2, 1010 if tall else 598, text, 44 if tall else 39,
                  w-140, accent, a, b)
    return "\n".join(events) + "\n"


def frames(work, plan, index, duration, lines, assets, target, cover=False):
    w, h = (1280, 720) if cover else dimensions(plan)
    still = None
    if assets:
        still = next((p for ext in (".png", ".jpg", ".jpeg")
                      if (p := assets / f"{index:02}{ext}").is_file()), None)
    title = plan["thumbnail"] if cover else plan["scenes"][index-1]["heading"]
    ass = overlay(w, h, plan["language"], index, len(plan["scenes"]), title,
                  duration, lines, still is not None, cover)
    (work / "layer.ass").write_text(ass, encoding="utf-8")
    inputs = ["-f", "lavfi", "-i", f"color=0x101825:s={w}x{h}:r=24:d={duration:.6f}"]
    graph = "[0:v]ass=layer.ass"
    if still:
        inputs += ["-protocol_whitelist", "file", "-f", "image2", "-pattern_type", "none", "-i", still.resolve()]
        x, y, pw, ph = (48, 380, 624, 472) if h > w else (704, 76, 494, 454)
        graph = (f"[1:v]scale={pw}:{ph}:force_original_aspect_ratio=increase,crop={pw}:{ph},"
                 f"setsar=1[art];[0:v][art]overlay={x}:{y},ass=layer.ass")
    output = (["-frames:v", "1", "-q:v", "2"] if cover else
              ["-frames:v", round(duration * 24), "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "18", "-pix_fmt", "yuv420p"])
    ff(work, *inputs, "-filter_complex", graph, *output, target)


def render(plan, folder, data, lines, assets, work):
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise ValueError(f"Install {tool} to render video")
    files = []
    for i, (start, end, sound) in enumerate(data, 1):
        local = [(a-start, b-start, t) for a, b, t in lines if start-.001 <= a < end-.001]
        frames(work, plan, i, end-start, local, assets, "shot.mp4")
        audio = (["-protocol_whitelist", "file", "-f", sound.suffix[1:],
                  "-i", sound] if sound else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"])
        ff(work, "-i", "shot.mp4", *audio, "-map", "0:v", "-map", "1:a", "-af", "apad",
           "-ar", "48000", "-ac", "1", "-t", f"{end-start:.6f}", "-c:v", "copy", "-c:a", "pcm_s16le", f"{i}.mkv")
        files.append(f"file '{i}.mkv'")
    (work / "concat.txt").write_text("\n".join(files), encoding="utf-8")
    ff(work, "-f", "concat", "-safe", "1", "-i", "concat.txt", "-c:v", "copy", "-c:a", "aac",
       "-b:a", "128k", "-movflags", "+faststart", folder / "video.mp4")
    frames(work, plan, 1, 1, [], assets, folder / "thumbnail.jpg", cover=True)
