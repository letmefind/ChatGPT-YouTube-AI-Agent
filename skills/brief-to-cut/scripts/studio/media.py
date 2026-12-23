"""Build a video from timed shots using FFmpeg, libass and optional local speech."""
import math
import os
from . import audio
from .audio import ff
from .editor import DEMO_ART, RTL


def dimensions(plan):
    return (720, 1280) if plan["format"] == "short" else (1280, 720)


def timing(plan, cfg, assets, work):
    timings = []
    start = 0
    data = []
    for i, scene in enumerate(plan["scenes"], 1):
        text = scene["narration"]
        sound = None
        if cfg.engine != "none":
            sound, duration, marks = audio.record(cfg, text, work, i, assets)
            timings.append(marks)
            length = duration + .32
        else:
            length = max(3.0, len(text.split()) / 2.45 + .4)
        # Whole video frames keep the scene boundaries and subtitle clock aligned.
        length = math.ceil(length * 24) / 24
        data.append((start, start + length, sound))
        start += length
    if plan["format"] == "short" and start > 180:
        raise ValueError("Over 180 seconds. Trim the narration or choose wide.")
    return data, timings


def phrases(tokens, language=None):
    """Keep short clauses intact when splitting narration into subtitle cues."""
    start = 0
    ends = ".?!؟。"
    while start < len(tokens):
        stop = min(len(tokens), start + 8)
        choices = range(start + 1, stop + 1)
        # Keep punctuation attached, including the space before a French question mark.
        breaks = [i for i in choices if i == len(tokens) or tokens[i][0] not in ends + ",،"]
        sentences = [i for i in breaks if tokens[i-1][-1] in ends]
        if sentences:
            stop = sentences[0]
        elif stop < len(tokens):
            target = start + (len(tokens)-start) / math.ceil((len(tokens)-start) / 8)
            pauses = [i for i in breaks if start + 3 <= i <= len(tokens)-3 and tokens[i-1][-1] in ",،:"]
            # Keep short English subordinate clauses together before looking for pauses in the audio.
            clauses = [i for i in breaks if language == "en" and start + 3 <= i <= len(tokens)-3
                       and abs(i-target) <= 2 and tokens[i].casefold() in
                       {"before", "after", "as", "when", "while", "because", "unless", "until"}]
            stop = min(pauses or clauses or breaks or [stop], key=lambda i: abs(i-target))
        yield start, stop
        start = stop


def captions(plan, data, timings=()):
    cues, methods = [], []
    for n, (scene, (a, b, _)) in enumerate(zip(plan["scenes"], data)):
        text = scene["narration"]
        tokens = text.split()
        spans = list(phrases(tokens, plan.get("language")))
        if timings:
            points, method = audio.boundaries(text, spans, timings[n])
            methods.append(method)
            points[-1] = b - a
        else:
            points = [(b-a)*i / len(tokens) for i, _ in spans] + [b-a]
            methods.append("text-estimate")
        for (i, j), lo, hi in zip(spans, points, points[1:]):
            cues.append((a+lo, a+hi, " ".join(tokens[i:j])))
    return cues, methods


def wrap(items, columns):
    """Balance nearby lines instead of leaving an isolated word below a long line."""
    best = [(0, [])]
    for end in range(1, len(items)+1):
        choices = []
        for start in range(end-1, -1, -1):
            row = " ".join(items[start:end])
            if len(row) > columns and start < end-1:
                break
            cost, rows = best[start]
            orphan = 10000 if row[0] in ".,،؟?!" else 0
            choices.append((cost + (columns-len(row))**2 + orphan, rows + [row]))
        best.append(min(choices))
    return best[-1][1]


def color(hexcode):
    return "&H" + hexcode[4:6] + hexcode[2:4] + hexcode[:2] + "&"


def clock(t):
    s, cs = divmod(round(t * 100), 100)
    return f"{s//3600}:{s//60%60:02}:{s%60:02}.{cs:02}"


def overlay(w, h, lang, index, count, heading, duration, lines, photo, cover=False):
    """Render type, geometric shapes and timing cues at the final canvas size."""
    tall = h > w
    font = "DejaVu Sans" if lang in RTL and os.name != "nt" else "Arial"
    ink, paper, accent = "101728", "FFF8EB", "FF896B"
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
        rows = wrap(items, width / max(1, size * .56))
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
        art_index = 5 if cover and assets == DEMO_ART else index
        still = next((p for ext in (".png", ".jpg", ".jpeg")
                      if (p := assets / f"{art_index:02}{ext}").is_file()), None)
    title = plan["thumbnail"] if cover else plan["scenes"][index-1]["heading"]
    ass = overlay(w, h, plan["language"], index, len(plan["scenes"]), title,
                  duration, lines, still is not None, cover)
    (work / "layer.ass").write_text(ass, encoding="utf-8")
    inputs = ["-f", "lavfi", "-i", f"color=0x101728:s={w}x{h}:r=24:d={duration:.6f}"]
    graph = "[0:v]ass=layer.ass"
    if still:
        inputs += ["-protocol_whitelist", "file", "-f", "image2", "-pattern_type", "none", "-i", still.resolve()]
        x, y, pw, ph = (48, 380, 624, 472) if h > w else (704, 110 if cover else 76, 510, 454)
        # Oversample the slow push-in to keep subpixel moves smooth on small images.
        n = round(duration * 24)
        scale = 1 if cover else 3
        motion = "" if cover else (
            f",zoompan=z='1+0.045*on/{n}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':"
            f"d={n}:s={pw}x{ph}:fps=24"
        )
        graph = (f"[1:v]scale={pw*scale}:{ph*scale}:force_original_aspect_ratio=increase,"
                 f"crop={pw*scale}:{ph*scale},setsar=1{motion}[art];"
                 f"[0:v][art]overlay={x}:{y},ass=layer.ass")
    output = (["-frames:v", "1", "-q:v", "2"] if cover else
              ["-frames:v", round(duration * 24), "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "18", "-pix_fmt", "yuv420p"])
    ff(work, *inputs, "-filter_complex", graph, *output, target)


def render(plan, folder, data, lines, assets, work, cfg, music):
    duration = data[-1][1]
    track = work / "stereo.wav"
    if cfg.engine != "none" or music:
        dry = folder / "narration.wav" if cfg.engine != "none" else work / "silence.wav"
        audio.stem(data, dry)
        audio.mix(work, dry, duration, cfg, music, track)
        soundtrack = ["-i", track]
    else:
        soundtrack = ["-f", "lavfi", "-t", f"{duration:.6f}", "-i", "anullsrc=r=48000:cl=mono"]
    files = []
    for i, (start, end, _) in enumerate(data, 1):
        local = [(a-start, b-start, t) for a, b, t in lines if start-.001 <= a < end-.001]
        frames(work, plan, i, end-start, local, assets, f"{i}.mp4")
        files.append(f"file '{i}.mp4'")
    (work / "concat.txt").write_text("\n".join(files), encoding="utf-8")
    ff(work, "-f", "concat", "-safe", "1", "-i", "concat.txt", *soundtrack,
       "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
       "-b:a", "192k", "-movflags", "+faststart", folder / "video.mp4")
    frames(work, plan, 1, 1, [], assets, folder / "thumbnail.jpg", cover=True)


def verify(path, expected, cues, resolution):
    """Reject truncated video, A/V drift and captions past the final frame before delivery."""
    import json
    result = audio.execute(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)],
                           path.parent)
    streams = {s["codec_type"]: s for s in json.loads(result.stdout)["streams"]}
    v, a = streams.get("video", {}), streams.get("audio", {})
    if (v.get("width"), v.get("height")) != resolution or v.get("codec_name") != "h264":
        raise ValueError("Missing video or unexpected resolution/codec")
    if a.get("codec_name") != "aac" or abs(float(a.get("duration", -1))-expected) > .09:
        raise ValueError("Missing audio or unexpected duration")
    if abs(float(v.get("duration", -1))-expected) > .042:
        raise ValueError("Video duration differs from storyboard")
    last = 0
    for start, end, text in cues:
        if start < last-.001 or start >= end or not text.strip():
            raise ValueError("Invalid or overlapping captions")
        last = end
    if not cues or abs(last-expected) > .042:
        raise ValueError("Captions do not reach the final frame")
    audio.execute(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(path),
                   "-map", "0:v", "-map", "0:a", "-f", "null", "-"], path.parent)
    return dict(width=v["width"], height=v["height"], duration=float(v["duration"]),
                captions=len(cues), decoded=True)
