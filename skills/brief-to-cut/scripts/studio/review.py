"""Build a self-contained review interface using only local media and downloads."""
from base64 import b64encode
from hashlib import sha256
from html import escape
from string import Template

from .editor import LANGUAGES, REF, RTL, stamp

ASSETS = REF.parent / "assets"
TEMPLATE = Template((ASSETS / "review.html").read_text(encoding="utf-8"))
SCRIPT = (ASSETS / "review.js").read_text(encoding="utf-8").replace("\r\n", "\n")
SCRIPT_HASH = b64encode(sha256(SCRIPT.encode()).digest()).decode()


def dashboard(plan, report, video, text, illustrated=False):
    lang = plan["language"]
    t = LANGUAGES[lang]
    rows = []
    for i, ((start, _), scene) in enumerate(zip(report["timeline"], plan["scenes"]), 1):
        heading = escape(scene["heading"])
        at = stamp(start)
        label = f"{t['play']} {at}" if video else f"{t['scene']} {i}"
        image = f' data-image="{i:02}.jpg"' if illustrated else ""
        rows.append(
            f'<article data-start="{start}"{image}>'
            f'<h3><button type="button" disabled><time dir="ltr" aria-label="{label}">{at}</time>'
            f'<span>{heading}</span></button></h3>'
            f'<p>{escape(scene["narration"])}</p>'
            f'<small><strong>{t["visual"]}</strong> · {escape(scene["visual"])}</small></article>'
        )

    files = [("script.txt", "script"), ("captions.srt", "captions"), ("plan.json", "plan"),
             ("description.txt", "description"), ("report.json", "checks")]
    if video:
        player = '<video src="video.mp4#t=0.1" preload="metadata" playsinline controls></video>'
        files[:0] = [("video.mp4", "video"), ("thumbnail.jpg", "cover")]
    else:
        first = plan["scenes"][0]
        if illustrated:
            player = f'<img src="01.jpg" alt="{escape(first["visual"])}">'
        else:
            player = f'<div class="cover">{escape(plan["thumbnail"])}</div>'
        player += f'<div class="legend" aria-live="polite">{escape(first["heading"])}</div>'
    if report["voice"] != "none":
        files.extend([("narration.wav", "narration"), ("voice.json", "profile")])
    if "experiment" in report:
        files += [("trial.json", "experiment"), ("scrambled.png", "input_frame"),
                  ("recovered.png", "output_frame"), ("original.png", "control")]
    if "direction" in report:
        files += [("direction.json", "direction")]
    if "selection" in report:
        files += [("selection.json", "selection")]
    if report.get("footage_log"):
        files.append(("footage.json", "footage"))
    downloads = "".join(f'<a href="{name}" download>{t.get(key,key.title().replace("_", " "))}</a>' for name, key in files)
    voice = t["silent"] if report["voice"] == "none" else escape(report["voice"])
    if report["music"] != "off":
        voice = (voice + " + " if report["voice"] != "none" else "") + t["music"]
    if report["voice"] not in ("none", "files"):
        voice += " · " + t["disclosure"]
    sources = "".join(f'<a href="{escape(u)}" rel="noreferrer">{escape(u)}</a>' for u in plan["sources"])
    detail = ""
    if "experiment" in report:
        e = report["experiment"]
        detail = f'{e["correct"]} / {e["total"]} tiles in the correct position'
    elif "direction" in report:
        detail = " · ".join(stamp(v) if k == "duration" else escape(v.title())
                            for k, v in report["direction"].items())
    elif report.get("visuals") == "layout preview only":
        detail = "Layout preview · No scene images supplied"
    diagnostics = ""
    if "video_seconds" in report:
        lo, hi = report["longest_without_clip"]
        metrics = [("footage", report["video_seconds"]), ("gap", hi-lo)]
        answer = report["editorial"]["first_answer_seconds"]
        if answer is not None:
            metrics.append(("answer", answer))
        diagnostics = "<dl>" + "".join(
            f'<dt>{t[key]}</dt><dd dir="ltr">{val:.1f} s</dd>' for key, val in metrics) + "</dl>"
    if report.get("review_notes"):
        items = "".join(f"<li>{escape(note)}</li>" for note in report["review_notes"])
        diagnostics += (f'<details class="checklist"><summary>{t["notes"]} '
                        f'({len(report["review_notes"])})</summary><ul dir="ltr" lang="en">{items}</ul></details>')
    return TEMPLATE.substitute(
        lang=lang, direction="rtl" if lang in RTL else "ltr", status=t["review"],
        title=escape(plan["title"]), angle=escape(plan["angle"]), layout=plan["format"],
        shots=t["shots"], count=len(rows), duration=stamp(report["duration"]), audio=voice,
        player=player, rows="".join(rows), downloads=downloads, download=t["download"],
        description=t["description"], body=escape(text), tags=escape("  ·  ".join(plan["tags"])),
        sources=sources, opening=t["opening"], pairing=t["pairing"],
        detail=detail, diagnostics=diagnostics,
        script=SCRIPT, digest=SCRIPT_HASH,
    )
