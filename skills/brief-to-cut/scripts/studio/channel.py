"""Local production queue. Only a separate, reviewed submission can reach YouTube."""

import json
import subprocess
import time
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path

from . import audio, bundle, cut, online, plan, presets, runtime, voice
from . import calendar_plan as cal
from . import channel_auth as auth

UTC = timezone.utc


def arguments(command):
    group = command("channel", "Plan, render and schedule reviewed episodes and Shorts")
    actions = group.add_subparsers(dest="operation", required=True)
    p = actions.add_parser("planner", help="Make a standalone offline scheduling form")
    p.add_argument("--out", type=Path, default=Path("runs/planner.html"))
    p = actions.add_parser("demo", help="Prepare a private practice Short with the included media")
    p.add_argument("--out", required=True, type=Path)
    p = actions.add_parser("init", help="Write an editable schedule and four prompts")
    p.add_argument("idea")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--zone", default="UTC")
    p.add_argument("--start", help="Local date YYYY-MM-DD. Default is tomorrow")
    p = actions.add_parser("connect", help="Authorize one channel with Google in your browser")
    p.add_argument("--client", required=True, type=Path)
    actions.add_parser("disconnect", help="Remove this computer's saved YouTube session")
    descriptions = {
        "plan": "Preview dates and times in the selected zone",
        "prepare": "Create missing job folders and refresh the writing prompts",
        "status": "Show each job's state without building or sending",
        "import": "Stage an existing MP4 for review without rendering or uploading",
        "review": "Preview one submission or queue its exact approval",
        "cancel": "Withdraw a pending approval before transfer",
        "tick": "Process due work once",
        "watch": "Process due work while this terminal stays open",
    }
    for action, description in descriptions.items():
        p = actions.add_parser(action, help=description)
        p.add_argument("root", type=Path)
        if action == "prepare":
            p.add_argument("--from-file", type=Path, help="Import a planner download into a fresh root")
        if action in ("import", "review", "cancel"):
            p.add_argument("job")
        if action == "import":
            p.add_argument("video", type=Path)
            p.add_argument("--title", required=True)
            p.add_argument("--description", required=True)
            p.add_argument("--tag", action="append", default=[])
        if action == "review":
            p.add_argument("--kids", required=True, choices=["yes", "no"])
            p.add_argument("--synthetic", required=True, choices=["yes", "no"])
            p.add_argument("--approve", metavar="REVIEW_ID")
        if action in ("tick", "watch"):
            p.add_argument("--job", help="Only process this job ID")
            p.add_argument("--build", action="store_true", help="Render due local plans")
            p.add_argument("--upload", action="store_true", help="Send due approved videos to YouTube")
            p.add_argument("--paid-draft", action="store_true", help="Buy missing scripts from OpenAI")
            p.add_argument(
                "--paid-images", action="store_true", help="Buy missing illustrations from OpenAI"
            )
            presets.arguments(p)
            p.add_argument("--profile", type=Path, help="Voice profile, otherwise silent")
            p.add_argument(
                "--paid-voice",
                choices=["openai"],
                help="Buy narration with an explicit matching OpenAI voice profile",
            )
            if action == "watch":
                p.add_argument("--seconds", type=int, default=60, help="Polling interval, minimum 10")


def now():
    return datetime.now(UTC)


def key(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def approval_file(path):
    # A downloaded project cannot supply its own approval.
    if auth.HOME.is_symlink() or (auth.HOME / "approved").is_symlink():
        raise ValueError("Use a private local folder")
    return auth.HOME / "approved" / (key(str(path.resolve())) + ".json")


def checked_path(root, job):
    path = root / job["id"]
    marker = path / "job.json"
    if path.is_symlink() or not marker.is_file() or marker.is_symlink():
        raise ValueError(f"Run channel prepare for {job['id']}")
    if plan.load(marker) != {k: job[k] for k in ("idea", "angle", "language", "format", "duration")}:
        raise ValueError("Idea or direction changed. Create a fresh workspace for replacements.")
    for name in ("notes.md", "plan.json", "assets", "review", "attempt.json", "receipt.json"):
        if (path / name).is_symlink():
            raise ValueError("Use local files in the queue")
    return path


def needs_media(story):
    return any(
        s.get("shot", {}).get("kind", "media") in ("media", "map", "document") for s in story["scenes"]
    )


def render(path, job, args):
    folder, source = path / "assets", path / "plan.json"
    if job not in cal.read(path.parent):
        raise ValueError("Schedule changed. Check channel plan and restart.")
    if not source.exists() and not args.paid_draft:
        return "waiting for plan.json"
    if args.paid_images and (
        (folder / "catalog.json").exists()
        or any(
            p.suffix.lower() in cut.CLIPS + cut.STILLS and p.suffix.lower() != ".png"
            for p in folder.iterdir()
        )
    ):
        raise ValueError("Keep paid illustrations separate from local catalog, clip or JPEG inputs")
    if source.exists() and not args.paid_images and not any(folder.iterdir()):
        raw = plan.load(source)
        if needs_media(plan.validate(raw)):
            return "waiting for media in assets"
    # Resolve prerequisites before any charge. Profiles can't silently enable a paid voice.
    selected = presets.select(args, job["format"])
    cfg = voice.Voice(language=job["language"])
    if args.profile:
        raw = plan.load(args.profile)
        if not isinstance(raw, dict):
            raise ValueError("Expected a voice profile")
        cfg = voice.Voice(**raw).check()
        if cfg.language != job["language"]:
            raise ValueError("Voice profile language must match the episode")
    if args.paid_voice and cfg.engine != args.paid_voice:
        raise ValueError("--paid-voice requires a matching OpenAI --profile")
    if cfg.engine in voice.CLOUD and cfg.engine != args.paid_voice:
        raise ValueError(
            "Use a local voice profile or explicitly select --paid-voice openai for an OpenAI profile"
        )
    cfg = voice.resolve(cfg)
    music = voice.GLOW if cfg.music == "glow" else None
    cut.preflight()
    audio.preflight(cfg, music)
    if not source.exists() or args.paid_images:
        online.secret("OPENAI_API_KEY")
    # Exclusive durable marker prevents retries of billable calls, even after a crash.
    with (path / "attempt.json").open("x", encoding="utf-8") as f:
        json.dump(
            {
                "started": now().isoformat(),
                "draft": selected.model if not source.exists() else None,
                "effort": selected.effort if not source.exists() else None,
                "images": selected.image_model if args.paid_images else None,
                "image_quality": selected.image_quality if args.paid_images else None,
                "voice": presets.TTS_MODEL if args.paid_voice else cfg.engine,
            },
            f,
        )
    if not source.exists():
        prompt, direction = cal.request(job, (path / "notes.md").read_text(encoding="utf-8"))
        story = runtime.generate(
            prompt, selected.model, direction, job["format"], job["language"], effort=selected.effort
        )
        if story["language"] != job["language"] or story["format"] != job["format"]:
            raise ValueError("Draft language or format differs from schedule")
        plan.dump(source, dict(story, direction=direction))
    story = plan.validate(plan.load(source))
    if (story["format"], story["language"]) != (job["format"], job["language"]):
        raise ValueError("Plan language or format differs from schedule")
    story["direction"] = dict(story.get("direction", {}), duration=job["duration"])
    plan.validate(story)
    catalog = folder / "catalog.json"
    if args.paid_images:
        online.illustrate(story, folder, selected.image_model, quality=selected.image_quality)
    elif not any(folder.iterdir()) and needs_media(story):
        # The story is now saved, so a later run reuses it without buying a second draft.
        (path / "attempt.json").unlink()
        return "waiting for media in assets"
    bundle.build(
        story,
        path / "review",
        True,
        assets=folder,
        cfg=cfg,
        music=music,
        catalog=catalog if catalog.exists() else None,
    )
    return "ready for review"


def validate_time(job, when):
    if job["publish"] and cal.point(job, "publish") <= when:
        raise ValueError("Publication time passed. Choose a future time and review again.")


def packet(path, job, channel, kids, synthetic):
    review = path / "review"
    for name in ["video.mp4", "metadata.json", "report.json"]:
        file = review / name
        if not file.is_file() or file.is_symlink():
            raise ValueError(f"Missing local review file {name}")
    report = plan.load(review / "report.json")
    verified = report.get("verification", {})
    if report.get("visuals") == "imported MP4":
        actual = report
        duration_ok = abs(verified["duration"] - job["duration"]) <= 0.5
    else:
        if (review / "plan.json").is_symlink():
            raise ValueError("Use a local review plan")
        actual = plan.validate(plan.load(review / "plan.json"))
        duration_ok = verified.get("duration") == job["duration"]
    if (
        not verified.get("decoded")
        or not duration_ok
        or actual["format"] != job["format"]
        or actual["language"] != job["language"]
    ):
        raise ValueError("Check rendered format, language, runtime and verification")
    settings = dict(
        privacyStatus="private", selfDeclaredMadeForKids=kids, containsSyntheticMedia=synthetic
    )
    if job["publish"]:
        settings["publishAt"] = cal.point(job, "publish").strftime("%Y-%m-%dT%H:%M:%SZ")
    body, signature = online.review(review, settings)
    if set(body["snippet"]) != {"title", "description", "tags"}:
        raise ValueError("Use the original metadata fields only")
    plan.check_metadata(body["snippet"])
    preview = dict(
        job=job,
        channel=channel,
        submission=body,
        media=str(review / "video.mp4"),
        notes=report.get("review_notes", []),
        fingerprint=signature,
    )
    if report.get("visuals") == "imported MP4":
        preview["imported_video"] = verified
    return preview, key(preview)[:20]


def review(path, job, args):
    if (path / "review/upload.lock").exists() or (path / "receipt.json").exists():
        raise ValueError("Check YouTube Studio for this existing upload")
    validate_time(job, now())
    channel = auth.saved()["channel"]
    kids, synthetic = args.kids == "yes", args.synthetic == "yes"
    preview, code = packet(path, job, channel, kids, synthetic)
    if not args.approve:
        return dict(preview=preview, approval=code, queued=False)
    if args.approve != code:
        raise ValueError("File, metadata, channel, choices or schedule changed. Review again.")
    auth.private_save(
        approval_file(path), dict(code=code, channel=channel, kids=kids, synthetic=synthetic)
    )
    return dict(
        queued=True, job=job["id"], channel=channel, upload=job["upload"], publish=job["publish"]
    )


def send(path, job):
    validate_time(job, now())
    approval = approval_file(path)
    saved = plan.load(approval)
    channel = saved["channel"]
    preview, code = packet(path, job, channel, saved["kids"], saved["synthetic"])
    if saved["code"] != code:
        raise ValueError("Approval stale. Review this cut again.")
    token = auth.access(channel["id"])
    if job not in cal.read(path.parent):
        raise ValueError("Schedule changed. Review the new times.")
    if not approval.is_file() or saved != plan.load(approval):
        raise ValueError("Approval cancelled or changed")
    result = online.upload(
        path / "review", preview["submission"]["status"], preview["fingerprint"], token=token
    )
    expected = preview["submission"]["status"].get("publishAt")
    result["channel"] = channel
    result["requested_publish"] = expected
    result["check_studio"] = result["privacy"] != "private" or result.get("publishAt") != expected
    plan.dump(path / "receipt.json", result)
    approval.unlink(missing_ok=True)
    return result


def state(path, job, when):
    if (path / "receipt.json").exists():
        return "sent, see receipt.json"
    if (path / "review/upload.lock").exists():
        return "upload locked, check Studio"
    if job["publish"] and cal.point(job, "publish") <= when:
        return "publication time passed"
    if (path / "review").exists():
        if not approval_file(path).is_file():
            return "waiting for approval"
        return "upload due" if when >= cal.point(job, "upload") else "queued"
    if (path / "attempt.json").exists():
        return (
            "build paused, inspect attempt.json"
            if "error" in plan.load(path / "attempt.json")
            else "build started, check worker"
        )
    return "build due" if when >= cal.point(job, "build") else "planned"


def cycle(root, items, args):
    results = {}

    # Dispatch due uploads before slow renders. An upload-only watcher can run separately.
    def priority(job):
        ready = (root / job["id"] / "review").exists()
        return (not ready, cal.point(job, "upload" if ready else "build"))

    for job in sorted(items, key=priority):
        path = root / job["id"]
        try:
            path = checked_path(root, job)
            status = state(path, job, now())
            if status == "upload due" and getattr(args, "upload", False):
                status = send(path, job)
            elif status == "build due" and getattr(args, "build", False):
                status = render(path, job, args)
            results[job["id"]] = status
        except (
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            RuntimeError,
            OSError,
            subprocess.TimeoutExpired,
        ) as e:
            message = (
                str(e) if not isinstance(e, subprocess.TimeoutExpired) else "Media operation timed out"
            )
            results[job["id"]] = {"error": message}
            if (
                getattr(args, "build", False)
                and not isinstance(e, FileExistsError)
                and (path / "attempt.json").is_file()
                and not (path / "review").exists()
                and not path.is_symlink()
            ):
                if not (path / "attempt.json").is_symlink():
                    marker = path / "attempt.json"
                    try:
                        attempt = plan.load(marker)
                    except (ValueError, OSError):
                        attempt = {}
                    plan.dump(
                        marker,
                        dict(attempt, error=message)
                        if isinstance(attempt, dict)
                        else dict(error=message),
                    )
    return results


def run(args):
    op = args.operation
    if op == "planner":
        from .editor import REF

        text = (REF.parent / "assets/schedule.html").read_text(encoding="utf-8")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as f:
            f.write(
                text.replace("__SLOTS__", json.dumps(cal.SLOTS))
                .replace("__PRESETS__", json.dumps(presets.selections()))
                .replace("__CHECKED__", presets.CHECKED)
            )
        return {"open": str(args.out.resolve())}
    if op == "connect":
        return auth.connect(args.client)
    if op == "disconnect":
        if auth.HOME.is_symlink() or (auth.HOME / "approved").is_symlink():
            raise ValueError("Use a private local folder")
        (auth.HOME / "youtube.json").unlink(missing_ok=True)
        for f in (auth.HOME / "approved").glob("*.json"):
            f.unlink()
        return dict(disconnected=True, revoke="https://myaccount.google.com/permissions")
    if op == "demo":
        return cal.practice(args.out, now())
    if op == "init":
        config = cal.template(args.idea, args.zone, args.start)
        items = cal.jobs(config)
        args.out.mkdir(parents=True, exist_ok=False)
        plan.dump(args.out / "schedule.json", config)
        return cal.prepare(args.out, items)
    if op == "prepare" and args.from_file:
        schedule = plan.load(args.from_file)
        cal.jobs(schedule)
        args.root.mkdir(parents=True, exist_ok=False)
        plan.dump(args.root / "schedule.json", schedule)
    root = args.root.resolve(strict=True)
    snapshot = plan.load(root / "schedule.json")
    items = cal.jobs(snapshot)
    if op == "plan":
        return items
    if op == "prepare":
        return cal.prepare(root, items)
    if getattr(args, "job", None) is not None:
        items = [j for j in items if j["id"] == args.job]
        if len(items) != 1:
            raise ValueError("Unknown job ID. Use channel plan.")
    if op == "import":
        from .import_video import import_cut

        path = checked_path(root, items[0])
        if approval_file(path).exists():
            raise ValueError("Cancel the previous approval first")
        validate_time(items[0], now())
        return import_cut(path, items[0], args)
    if op == "cancel":
        path = root / items[0]["id"]
        approval_file(path).unlink(missing_ok=True)
        return dict(
            cancelled=args.job, note="Local queue only. Check Studio for uploads already started."
        )
    if op == "review":
        return review(checked_path(root, items[0]), items[0], args)
    if op == "status":
        return cycle(root, items, args)
    if (args.paid_draft or args.paid_images or args.paid_voice or args.profile) and not args.build:
        raise ValueError("Use --build to enable production")
    if args.paid_voice and not args.profile:
        raise ValueError("Choose a matching voice profile with --profile")
    if not (args.build or args.upload):
        raise ValueError("Choose --build or --upload. For a preview use channel status.")
    if op == "tick":
        return cycle(root, items, args)
    if args.seconds < 10:
        raise ValueError("Poll at least ten seconds apart")
    # Keep one immutable schedule per run. Restart after editing.
    previous = None
    while True:
        if plan.load(root / "schedule.json") != snapshot:
            raise ValueError("Schedule changed. Check channel plan and restart.")
        result = cycle(root, items, args)
        if result != previous:
            print(json.dumps(result, ensure_ascii=False), flush=True)
            previous = result
        if args.upload and all((root / j["id"] / "receipt.json").is_file() for j in items):
            return dict(completed=True)
        if not args.upload and all((root / j["id"] / "review").exists() for j in items):
            return dict(completed=True, next_step="Review each video before upload.")
        time.sleep(args.seconds)
