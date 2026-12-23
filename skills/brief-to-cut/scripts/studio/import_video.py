"""Copy a finished MP4 into the review queue. Never render, authorize or upload it."""

import hashlib
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from . import audio, plan


def inspect(path, job):
    # Force local MP4 input even if an unrelated file has an MP4 extension.
    source = ["-protocol_whitelist", "file", "-f", "mov", "-i", str(path)]
    result = audio.execute(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", *source], path.parent
    )
    streams = json.loads(result.stdout)["streams"]
    videos = [s for s in streams if s["codec_type"] == "video"]
    sounds = [s for s in streams if s["codec_type"] == "audio"]
    if len(videos) != 1 or len(sounds) != 1:
        raise ValueError("Provide one video track and one audio track")
    v, a = videos[0], sounds[0]
    if v["codec_name"] != "h264" or a["codec_name"] != "aac":
        raise ValueError("Export the MP4 with H.264 video and AAC audio")
    width, height = v["width"], v["height"]
    for data in v.get("side_data_list", []):
        if abs(data.get("rotation", 0)) % 180 == 90:
            width, height = height, width
    if width == height or (width > height) != (job["format"] == "wide"):
        raise ValueError("Video orientation differs from the selected slot")
    duration, sound = [float(s.get("duration", 0)) for s in (v, a)]
    if not all(math.isfinite(x) and 0 < x <= 43200 for x in (duration, sound)):
        raise ValueError("Expected audio and video durations up to 12 hours")
    if abs(duration - sound) > 0.5:
        raise ValueError("Audio and video differ by more than half a second")
    if job["format"] == "short" and duration > 180:
        raise ValueError("Use a vertical slot for videos over 180 seconds")
    if abs(duration - job["duration"]) > 0.5:
        raise ValueError(
            f"MP4 is {duration:g}s. Prepare a schedule with the corresponding whole seconds."
        )
    audio.execute(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            *source,
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-f",
            "null",
            "-",
        ],
        path.parent,
        timeout=max(600, duration * 2),
    )
    return dict(width=width, height=height, duration=duration, decoded=True)


def import_cut(path, job, args):
    source = args.video
    if source.is_symlink() or source.suffix.lower() != ".mp4" or not source.is_file():
        raise ValueError("Choose a local MP4 file")
    if source.stat().st_size > 256 * 1024**3:
        raise ValueError("Split or compress files over 256 GiB")
    if any((path / name).exists() for name in ("review", "receipt.json", "attempt.json")):
        raise ValueError("This slot is already in use. Choose a fresh job.")
    metadata = dict(title=args.title, description=args.description, tags=args.tag)
    plan.check_metadata(metadata)
    # Share the builder's exclusive marker. A concurrent build cannot claim this job.
    marker = path / "attempt.json"
    with marker.open("x", encoding="utf-8") as lock:
        json.dump({"source": "import"}, lock)
    try:
        with TemporaryDirectory(dir=path) as temp:
            stage = Path(temp) / "review"
            stage.mkdir()
            media = stage / "video.mp4"
            digest = hashlib.sha256()
            with source.open("rb") as src, media.open("xb") as dest:
                for chunk in iter(lambda: src.read(1024 * 1024), b""):
                    digest.update(chunk)
                    dest.write(chunk)
            verified = inspect(media, job)
            plan.dump(stage / "metadata.json", metadata)
            plan.dump(
                stage / "report.json",
                dict(
                    visuals="imported MP4",
                    duration=verified["duration"],
                    verification=verified,
                    sha256=digest.hexdigest(),
                    format=job["format"],
                    language=job["language"],
                    review_notes=[
                        "Confirm the spoken language, rights, credits, audio and captions manually."
                    ],
                ),
            )
            stage.rename(path / "review")
    finally:
        marker.unlink(missing_ok=True)
    return dict(
        job=job["id"],
        video=str(path / "review/video.mp4"),
        verification=verified,
        queued=False,
        next_step="Watch the MP4 and check metadata.json before channel review.",
    )
