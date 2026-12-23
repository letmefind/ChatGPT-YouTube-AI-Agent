"""Portable, inert render inputs. Never call a writing, media or speech provider."""
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import wave

from . import audio, cut, media, plan, runtime, voice
from .stock import digest


def freeze(stage, story, shots, data, lines, cfg, music):
    root = stage/"replay"
    root.mkdir()
    scenes, copies, frames = [], {}, []
    for i, (scene, shot, (a, b, take)) in enumerate(zip(story["scenes"], shots, data), 1):
        scene = dict(scene, shot=scene.get("shot", {"kind": "media"}).copy())
        if "path" in shot:
            path = Path(shot["path"])
            if path not in copies:
                name = f"picture-{i:04}"+path.suffix.lower()
                copyfile(path, root/name)
                copies[path] = name
            scene["shot"]["file"] = copies[path]
        scenes.append(scene)
        frames.append(round((b-a)*24))
        if take:
            copyfile(take, root/f"take-{i:04}.wav")
    bed = None
    if music:
        bed = "music"+music.suffix.lower()
        copyfile(music, root/bed)
    plan.dump(root/"plan.json", dict(story, scenes=scenes))
    copyfile(stage/"captions.srt", root/"captions.srt")
    plan.dump(root/"lock.json", dict(version=1, frames=frames, lines=lines,
              narration=cfg.engine != "none", score=cfg.music == "score", bed=bed,
              music_db=cfg.music_db, files={f.name: digest(f) for f in root.iterdir()},
              original=digest(stage/"video.mp4")))


def run(root, out):
    if out.exists() or out.is_symlink():
        raise ValueError("Choose a fresh output directory")
    root = root.resolve(strict=True)
    out = out.resolve()
    if (root/"lock.json").is_symlink():
        raise ValueError("Expected a local lock file")
    lock = plan.load(root/"lock.json")
    if lock["version"] != 1 or lock["bed"] not in (None, "music.mp3", "music.wav"):
        raise ValueError("Unsupported render lock")

    def checked(name):
        path = root/name
        if path.is_symlink() or not path.is_file() or digest(path) != lock["files"].get(name):
            raise ValueError(f"Missing or changed replay input: {name}")
        return path

    story = plan.validate(plan.load(checked("plan.json")))
    if any("file" not in s.get("shot", {}) for s in story["scenes"]
           if s.get("shot", {}).get("kind", "media") in ("media", "map", "document")):
        raise ValueError("Frozen pictures require explicit filenames")
    shots = cut.resolve(story, root)
    if len(shots) != len(lock["frames"]):
        raise ValueError("Wrong number of locked shots")
    cfg = voice.Voice(language=story["language"], engine="files" if lock["narration"] else "none",
                      music="score" if lock["score"] else "off", music_db=lock["music_db"]).check()
    music = checked(lock["bed"]) if lock["bed"] else None
    frames, data, seen = 0, [], set()
    for i, (shot, count) in enumerate(zip(shots, lock["frames"]), 1):
        if type(count) is not int or not 2 <= count <= 24*181:
            raise ValueError("Invalid locked shot length")
        if "path" in shot and shot["file"] not in seen:
            checked(shot["file"])
            seen.add(shot["file"])
        path = checked(f"take-{i:04}.wav") if lock["narration"] else None
        if path:
            with wave.open(str(path), "rb") as wav:
                if wav.getparams()[:3] != (1, 2, audio.RATE) or wav.getnframes() > count*audio.FRAME:
                    raise ValueError("Invalid locked narration")
        data.append((frames/24, (frames+count)/24, path))
        frames += count
    runtime.check_format(story["format"], frames/24)
    if story["direction"].get("duration", frames/24)*24 != frames:
        raise ValueError("Locked runtime mismatch")
    lines = lock["lines"]
    end = 0
    for a, b, text in lines:
        plan.clean(text, 360)
        if not end-.001 <= a < b <= frames/24+.001:
            raise ValueError("Invalid locked captions")
        end = b
    cut.preflight()
    audio.preflight(cfg, music)
    out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out.parent) as folder:
        work = Path(folder)
        stage = work/"result"
        stage.mkdir()
        copyfile(checked("captions.srt"), stage/"captions.srt")
        cut.render(stage, work, story, shots, data, lines, cfg, music)
        result = media.verify(stage/"video.mp4", frames/24, lines, cut.dimensions(story))
        result["sha256"] = digest(stage/"video.mp4")
        result["byte_identical"] = result["sha256"] == lock["original"]
        plan.dump(stage/"verification.json", result)
        stage.rename(out)
    return result
