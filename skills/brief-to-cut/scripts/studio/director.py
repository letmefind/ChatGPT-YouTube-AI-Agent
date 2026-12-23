"""Share a single creative brief between chat, CLI, export and the local studio."""
import json
import re
from pathlib import Path

from .editor import REF
from . import runtime

OPTIONS = {
    "content": ["documentary", "explainer", "tutorial", "experiment", "news"],
    "story": ["mystery", "journey", "cause-effect", "step-by-step", "comparison"],
    "look": ["cinematic", "print", "electric"],
    "animation": ["smooth", "kinetic", "restrained"],
    "pace": ["measured", "balanced", "brisk"],
    "captions": ["burn", "sidecar"],
}
QUESTIONS = {
    "content": "What are we making?", "story": "How should the story unfold?",
    "look": "What should it look like?", "animation": "How should it move?",
    "pace": "How fast should we cut?", "captions": "Show subtitles in the picture?"
}
STRUCTURES = {
    "mystery": "Open on an observable contradiction. Test a plausible explanation, uncover the missing fact, then revisit the opening.",
    "journey": "Follow one object or person across places. Show the obstacle, the decision and its consequence.",
    "cause-effect": "Show an outcome first. Trace it back through visible causes. Change one assumption and explain the consequence.",
    "step-by-step": "Show the finished result, each physical action, a common failure and a way to check success.",
    "comparison": "Give two cases the same test. Show evidence in the same units, then state where the comparison breaks down."
}
ART = {
    "cinematic": "Observational documentary photography, directional light, deep teal shadows, warm highlights, tangible surfaces.",
    "print": "Editorial cut-paper illustration, warm ivory stock, ink black and vermilion, tactile grain, bold silhouettes.",
    "electric": "Vivid digital illustration, ultramarine and citrus, dramatic geometry, sharp outlines, layered foreground."
}


def arguments(p, writing=True):
    g = p.add_argument_group("Creative direction")
    g.add_argument("--duration", help="Target seconds, 12:30, 1:15:00 or 1h15m. Paid writing uses one request per started 120s.")
    g.add_argument("--mode", choices=["auto", "ask"], help="Auto by default. Ask uses interactive numbered choices")
    g.add_argument("--direction", type=Path, help="Local creative settings JSON, independent of voice.json")
    for key, values in OPTIONS.items():
        if writing or key not in ("story", "content"):
            g.add_argument("--" + key, choices=["auto", *values], help=QUESTIONS[key])


def check(obj):
    if not isinstance(obj, dict) or set(obj) - OPTIONS.keys() - {"duration", "format"}:
        raise ValueError("Choose known direction fields only")
    for key, value in obj.items():
        if key == "duration":
            if type(value) is not int:
                raise ValueError("Save duration as whole seconds")
            runtime.parse(value)
            continue
        if key == "format":
            if value not in runtime.FORMATS:
                raise ValueError("Choose short, vertical or wide")
            continue
        if value not in ["auto", *OPTIONS[key]]:
            raise ValueError(f"Unknown {key}. Choose auto or " + ", ".join(OPTIONS[key]))
    return obj


def defaults(topic, layout, user):
    topic = topic.lower()
    content = "explainer"
    for kind, pattern in [
        ("tutorial", r"\bhow to\b|step.by.step|آموزش|tutorial|anleitung"),
        ("experiment", r"experiment|challenge|آزمایش|experimento"),
        ("news", r"breaking|news|اخبار|noticias"),
        ("documentary", r"oil|forecast|history|pipeline|crisis|نفت|تاریخ|prévision|petróleo|documentary")]:
        if re.search(pattern, topic):
            content = kind
            break
    content = user.get("content", content)
    story, look = {
        "documentary": ("journey", "cinematic"), "experiment": ("comparison", "electric"),
        "news": ("cause-effect", "print"), "tutorial": ("step-by-step", "cinematic"),
        "explainer": ("mystery", "electric" if layout == "short" else "print"),
    }[content]
    fast = layout == "short" and content not in ("documentary", "tutorial")
    return dict(content=content, story=story, look=look,
                animation="kinetic" if fast else "smooth",
                pace="brisk" if fast else "measured" if content == "documentary" else "balanced",
                captions="burn" if layout == "short" else "sidecar") | user


def settings(args, topic, layout, existing=None):
    data = check(existing or {}).copy()
    if args.direction:
        data.update(check(json.loads(args.direction.read_text(encoding="utf-8-sig"))))
    for k in OPTIONS:
        if getattr(args, k, None):
            data[k] = getattr(args, k)
    if args.duration is not None:
        if args.duration == "auto":
            data.pop("duration", None)
        else:
            data["duration"] = runtime.parse(args.duration)
    seconds = data.get("duration", 0)
    saved = data.pop("format", None)
    if seconds > 120 and (args.action == "produce" or getattr(args, "ai", False)) and not args.duration:
        raise ValueError(f"Saved runtime needs {(seconds+119)//120} paid writing calls. "
                         f"Set --duration {seconds} to request them explicitly.")
    if layout is None:
        layout = saved or ("wide" if seconds > 180 else "short")
        args.format = layout
    runtime.check_format(layout, seconds)
    chosen = {k: v for k, v in data.items() if v != "auto"}
    if args.mode == "ask":
        for key, values in OPTIONS.items():
            if key in chosen or not hasattr(args, key):
                continue
            default = defaults(topic, layout, chosen)[key]
            menu = "  ".join(f"{i} {v}" for i, v in enumerate(values, 1))
            try:
                reply = input(f"{QUESTIONS[key]}  [Enter = {default}]  {menu}\n> ").lower().strip()
            except EOFError:
                raise ValueError("Ask needs a terminal. Use --mode auto or --direction FILE.") from None
            if reply.isdecimal() and 1 <= int(reply) <= len(values):
                reply = values[int(reply)-1]
            if reply not in ("", "auto"):
                chosen[key] = check({key: reply})[key]
    profile = defaults(topic, layout, chosen)
    if seconds or saved:
        profile["format"] = layout
    return profile


def instructions(d):
    count = {"measured": "5–8", "balanced": "4–6", "brisk": "2–4"}[d["pace"]]
    return ("Creative direction\n" + json.dumps(d) + "\n" + STRUCTURES[d["story"]] +
            "\n" + ART[d["look"]] + f"\nTarget {count} seconds per shot. "
            "Consider three different openings, choose the one that can be shown. "
            "Name a concrete object, location or person in the first line. Establish stakes early. "
            "Make each shot answer the last question and motivate the next. "
            "Write the visual as a filmable action with framing, a change on screen and a reason to cut. "
            "Alternate wide shots, details and visual evidence. State the source and uncertainty of a forecast. "
            "End with a consequence or test the viewer can use. Avoid recaps of the same numbers."
            + runtime.writing(d))


def studio(path):
    template = (REF.parent / "assets/direction.html").read_text(encoding="utf-8")
    page = template.replace("__OPTIONS__", json.dumps(OPTIONS)).replace("__QUESTIONS__", json.dumps(QUESTIONS))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        f.write(page)
    return {"open": str(path), "offline": True}
