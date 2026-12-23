"""One local wall clock per event. Advance dates, never add fixed UTC hours."""

import re
from datetime import date, datetime, timedelta, timezone
from shutil import copyfile
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from . import editor, plan, reference, runtime

UTC = timezone.utc
SLOTS = [
    dict(
        id="main",
        format="wide",
        duration=480,
        build="0 08:00",
        upload="0 16:00",
        publish="0 19:00",
        angle="Answer the question with a concrete demonstration and a counterexample.",
    ),
    dict(
        id="short-1",
        format="short",
        duration=35,
        build="0 10:00",
        upload="0 17:00",
        publish="0 21:00",
        angle="Show one surprising result. Explain the reveal in this Short.",
    ),
    dict(
        id="short-2",
        format="short",
        duration=40,
        build="1 08:00",
        upload="1 12:00",
        publish="1 18:00",
        angle="Test one common misconception with a visible comparison.",
    ),
    dict(
        id="short-3",
        format="short",
        duration=45,
        build="2 09:00",
        upload="2 14:00",
        publish="2 19:00",
        angle="Walk through one useful experiment a beginner can repeat.",
    ),
]


def zone(name):
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError(
            "Use an IANA zone such as Europe/Stockholm. Install tzdata if missing."
        ) from None


def template(idea, tz, start=None):
    tomorrow = datetime.now(zone(tz)).date() + timedelta(days=1)
    return dict(
        timezone=tz,
        start=start or tomorrow.isoformat(),
        every_days=3,
        language="en",
        ideas=[idea],
        slots=[s.copy() for s in SLOTS],
    )


def practice(root, when):
    """Prepare a private job that can exercise the normal queue without API calls."""
    story = plan.load(editor.example("en"))
    start = when.astimezone(UTC).replace(second=0, microsecond=0)
    upload = start + timedelta(minutes=1)
    cfg = template(story["title"], "UTC", start.date().isoformat())
    cfg["slots"] = [
        dict(
            SLOTS[1],
            duration=24,
            publish=None,
            build=start.strftime("0 %H:%M"),
            upload=f"{(upload.date() - start.date()).days} {upload:%H:%M}",
            angle=story["angle"],
        )
    ]
    items = jobs(cfg)
    root.mkdir(parents=True, exist_ok=False)
    plan.dump(root / "schedule.json", cfg)
    result = prepare(root, items)
    path = root / items[0]["id"]
    plan.dump(path / "plan.json", story)
    for i in range(1, len(story["scenes"]) + 1):
        name = f"{i:02}.jpg"
        copyfile(editor.DEMO_ART / name, path / "assets" / name)
    return dict(result, job=items[0]["id"], private=True, next_step="Run channel tick with --build")


def instant(day, value, tz):
    if not isinstance(value, str) or not re.fullmatch(r"\d{1,4} (?:[01]\d|2[0-3]):[0-5]\d", value):
        raise ValueError("Each time needs a day offset and 24-hour clock, for example 1 08:30")
    days, hm = value.split()
    wall = datetime.combine(day + timedelta(days=int(days)), datetime.strptime(hm, "%H:%M").time())
    clear = {wall.replace(tzinfo=tz, fold=f).astimezone(UTC) for f in (0, 1)}
    if len(clear) != 1 or next(iter(clear)).astimezone(tz).replace(tzinfo=None) != wall:
        raise ValueError(f"{wall} is skipped or ambiguous in {tz}. Pick a different time.")
    return next(iter(clear))


def jobs(config):
    if not isinstance(config, dict) or set(config) != {
        "timezone",
        "start",
        "every_days",
        "language",
        "ideas",
        "slots",
    }:
        raise ValueError("Use the schedule.json fields from channel init")
    tz = zone(config["timezone"])
    start = date.fromisoformat(config["start"])
    ideas, slots = config["ideas"], config["slots"]
    if not isinstance(ideas, list) or not ideas or not isinstance(slots, list) or not slots:
        raise ValueError("Add at least one idea and one slot")
    if config["language"] not in editor.LANGUAGES:
        raise ValueError("Choose a supported language code")
    if type(config["every_days"]) is not int or config["every_days"] < 1:
        raise ValueError("every_days must be a positive whole number")
    seen, result = set(), []
    for i, idea in enumerate(ideas):
        plan.clean(idea, 500)
        if reference.looks_like_link(idea) or idea.strip().casefold() in seen:
            raise ValueError("Use distinct original questions. Review reference videos separately.")
        seen.add(idea.strip().casefold())
        names = set()
        for slot in slots:
            if not isinstance(slot, dict) or set(slot) - {"every_days"} != set(SLOTS[0]):
                raise ValueError("Check slot fields against the example")
            name = slot["id"]
            if (
                not isinstance(name, str)
                or not re.fullmatch("[a-z][a-z0-9-]{0,30}", name)
                or name in names
            ):
                raise ValueError("Use unique slot IDs starting with a lowercase letter")
            names.add(name)
            n = slot.get("every_days", config["every_days"])
            if type(n) is not int or n < 1 or slot["format"] not in runtime.FORMATS:
                raise ValueError("Check slot interval and format")
            plan.clean(slot["angle"], 500)
            length = runtime.parse(slot["duration"])
            runtime.check_format(slot["format"], length)
            day = start + timedelta(days=i * n)
            build, upload, publish = [
                instant(day, slot[k], tz) if slot[k] is not None else None
                for k in ("build", "upload", "publish")
            ]
            if not build or not upload or upload <= build or (publish and publish <= upload):
                raise ValueError(f"{name} needs build before upload and a later publish time or null")

            def stamp(moment):
                return moment.astimezone(tz).isoformat(timespec="minutes") if moment else None

            result.append(
                dict(
                    id=f"{i + 1:03}-{name}",
                    idea=idea,
                    angle=slot["angle"],
                    language=config["language"],
                    format=slot["format"],
                    duration=length,
                    build=stamp(build),
                    upload=stamp(upload),
                    publish=stamp(publish),
                )
            )
    return result


def read(root):
    return jobs(plan.load(root / "schedule.json"))


def point(job, which):
    return datetime.fromisoformat(job[which]).astimezone(UTC)


def request(job, notes):
    from . import director

    brief = job["angle"] + "\n" + notes
    cfg = director.defaults(job["idea"], job["format"], {"duration": job["duration"]})
    prompt = plan.prompt(job["idea"], job["language"], job["format"], brief)
    return prompt + "\n" + director.instructions(cfg), cfg


def prepare(root, items):
    for job in items:
        path = root / job["id"]
        path.mkdir(exist_ok=True)
        if path.is_symlink() or any(
            (path / name).is_symlink() for name in ("notes.md", "job.json", "prompt.md", "assets")
        ):
            raise ValueError("Use local job folders")
        marker = path / "job.json"
        identity = {key: job[key] for key in ("idea", "angle", "language", "format", "duration")}
        if marker.exists() and plan.load(marker) != identity:
            raise ValueError(
                f"{path.name} changed. Keep existing ideas in order or start a fresh workspace."
            )
        if not marker.exists():
            plan.dump(marker, identity)
        (path / "assets").mkdir(exist_ok=True)
        notes = path / "notes.md"
        if not notes.exists():
            notes.touch()
        prompt, cfg = request(job, notes.read_text(encoding="utf-8"))
        (path / "prompt.md").write_text(
            plan.handoff(prompt, job["language"], cfg, job["format"]), encoding="utf-8"
        )
    return dict(prepared=len(items), folder=str(root))
