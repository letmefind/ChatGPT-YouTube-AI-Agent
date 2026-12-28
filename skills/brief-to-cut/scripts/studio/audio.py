"""Local PCM analysis, caption timing, ducking and two-pass loudness mastering."""
import array
import json
import math
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from . import voice
from .plan import dump

RATE = 48000
FRAME = RATE // 24


def execute(args, cwd, timeout=600):
    env = dict(os.environ, XDG_CACHE_HOME=str(cwd / ".cache"))
    result = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, errors="replace", timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed: {result.stderr[-700:]}")
    return result


def ff(cwd, *args, timeout=600):
    execute(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *map(str, args)], cwd, timeout=timeout)


def preflight(cfg, music=None):
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise ValueError(f"Install {tool} to render audio or video")
    if music:
        # Fail before any paid synthesis if the music cannot be decoded.
        ff(music.parent, "-protocol_whitelist", "file", "-f", music.suffix[1:].lower(),
           "-i", music, "-map", "0:a:0", "-t", "0.5", "-f", "null", "-")
    if cfg.engine == "openai":
        voice.realtime.connector()
    if cfg.engine == "kokoro":
        voice.kokoro()


def energy(path):
    """Measure 20 ms frames of signed 16-bit mono audio without a NumPy dependency."""
    with wave.open(str(path), "rb") as stream:
        seconds = stream.getnframes() / RATE
        levels = []
        while chunk := stream.readframes(RATE // 50):
            samples = array.array("h", chunk)
            if sys.byteorder == "big":
                samples.byteswap()
            levels.append(max(abs(min(samples)), abs(max(samples))) / 32768)
    if not .1 < seconds <= 180 or max(levels, default=0) < .001:
        raise ValueError("Empty, silent or invalid narration. Try another speaker, Kokoro or WAV files.")
    return seconds, levels


def record(cfg, text, work, number, assets=None):
    if cfg.engine == "files":
        raw = (assets / f"{number:02}.wav").resolve(strict=True)
        alignment = None
    else:
        try:
            raw, alignment = voice.synthesize(cfg, text, work)
        except voice.realtime.TakeError as exc:
            raise ValueError(f"Narration take {number} failed. {exc}") from None
    path = work / f"take-{number}.wav"
    ff(work, "-protocol_whitelist", "file", "-f", raw.suffix[1:].lower(), "-i", raw,
       "-map", "0:a:0", "-vn", "-t", "181", "-ar", RATE, "-ac", "1",
       "-af", "highpass=f=65", "-c:a", "pcm_s16le", path)
    seconds, levels = energy(path)
    # Bring very quiet takes up before ducking. Limit gain to protect headroom.
    peak = max(levels)
    if peak < .22:
        boosted = work / f"level-{number}.wav"
        ff(work, "-i", path, "-af", f"volume={min(15, .36/peak)}", "-c:a", "pcm_s16le", boosted)
        path = boosted
    return path, seconds, (seconds, levels, alignment)


def boundaries(text, spans, timing):
    """Use exact character starts if valid, otherwise seek nearby low-energy gaps."""
    seconds, levels, marks = timing
    tokens = list(re.finditer(r"\S+", text))
    if isinstance(marks, dict):
        chars = marks.get("characters")
        times = marks.get("character_start_times_seconds")
        if (chars == list(text) and isinstance(times, list) and len(times) == len(text)
                and all(type(t) in (float, int) and 0 <= t <= seconds for t in times)
                and all(a <= b for a, b in zip(times, times[1:]))):
            starts = [times[tokens[i].start()] for i, _ in spans]
            if all(a < b for a, b in zip(starts, starts[1:] + [seconds])):
                return [0, *starts[1:], seconds], "provider"
    weights = [max(2, len(m.group()) ** .76) for m in tokens]
    total = sum(weights)
    threshold = max(levels) * .035
    active = [i for i, level in enumerate(levels) if level > threshold]
    first, last = active[0] / 50, min(seconds, (active[-1] + 1) / 50)
    points = [0]
    for j, (i, _) in enumerate(spans[1:], 1):
        estimate = first + (last-first) * sum(weights[:i]) / total
        minimum = min(.38, seconds / (2 * len(spans)))
        low, high = points[-1] + minimum, seconds - minimum * (len(spans)-j)
        estimate = min(high, max(low, estimate))
        # Prefer natural pauses close to the estimated phrase boundary.
        radius = min(.54, seconds / (2 * len(spans)))
        candidates = [i / 50 for i in range(2, len(levels)-2)
                      if low <= i/50 <= high and abs(i/50-estimate) <= radius
                      and max(levels[i-2:i+3]) < threshold]
        points.append(min(candidates, key=lambda x: abs(x-estimate), default=estimate))
    return points + [seconds], "audio-estimate"


def stem(data, target):
    """Each shot starts on the same 24 fps clock as video. Retain the dry voice for edits."""
    with wave.open(str(target), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        for a, b, clip in data:
            size = round((b-a) * 24) * FRAME
            if clip:
                with wave.open(str(clip), "rb") as stream:
                    chunk = stream.readframes(size)
            else:
                chunk = b""
            out.writeframesraw(chunk.ljust(size*2, b"\0"))


def loudness(work, path, goal=-16):
    target = f"loudnorm=I={goal}:LRA=8:TP=-1.8"
    run = execute(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path),
                   "-af", target + ":print_format=json", "-f", "null", "-"], work)
    payload, _ = json.JSONDecoder().raw_decode(run.stderr[run.stderr.rindex("{"):])
    keys = {"input_i": "measured_I", "input_tp": "measured_TP", "input_lra": "measured_LRA",
            "input_thresh": "measured_thresh", "target_offset": "offset"}
    if not all(math.isfinite(float(payload[k])) for k in keys):
        return "alimiter=limit=0.8:level=0:latency=1"
    return target + ":linear=true" + "".join(f":{v}={payload[k]}" for k, v in keys.items())


def mix(work, source, duration, cfg, music, output, preview=False, offset=0):
    """Prepare a stereo mix, lowering the music under speech. Never send music to a service."""
    mixed = work / "mix.wav"
    end = f"{duration:.6f}"
    fade = min(1.25, duration/3)
    inputs = ["-i", source]
    graph = ("[0:a]acompressor=threshold=0.14:ratio=2:attack=10:release=130,"
             "pan=stereo|c0=c0|c1=c0[voice];")
    if music:
        # Keep the music input finite even if the user supplies a very short loop.
        seek = []
        if offset:
            seconds = float(execute(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                     "-of", "csv=p=0", "-protocol_whitelist", "file",
                                     "-f", music.suffix[1:].lower(), str(music)], work).stdout)
            if seconds > 0:
                seek = ["-ss", f"{offset % seconds:.6f}"]
        inputs += ["-stream_loop", "-1", "-protocol_whitelist", "file",
                   "-f", music.suffix[1:].lower(), *seek, "-t", end, "-i", music]
        graph += (f"[1:a]aresample={RATE},aformat=channel_layouts=stereo,"
                  f"loudnorm=I=-18:LRA=8:TP=-2,aresample={RATE},"
                  f"volume={cfg.music_db if cfg.engine != 'none' else 0}dB,"
                  f"afade=t=in:d={min(.35, fade)},afade=t=out:st={duration-fade}:d={fade}[bed];"
                  "[voice]asplit[main][key];"
                  "[bed][key]sidechaincompress=threshold=0.028:ratio=4:attack=18:release=420[duck];"
                  "[main][duck]amix=inputs=2:duration=first:normalize=0[sum];")
    else:
        graph += "[voice]anull[sum];"
    graph += "[sum]apad,atrim=duration=" + end
    if preview:
        graph += f",afade=t=out:st={duration-min(.12, fade)}:d={min(.12, fade)}"
    graph += "[out]"
    ff(work, *inputs, "-filter_complex", graph, "-map", "[out]", "-ar", RATE,
       "-c:a", "pcm_s16le", "-t", end, mixed)
    # Loudnorm may emit variable packet durations. Rebuild sample timestamps and
    # pad to the exact frame boundary before encoding, including the final pause.
    size = round(duration * RATE)
    finish = (f",aresample={RATE},asetpts=N/SR/TB,apad=whole_len={size},"
              f"atrim=end_sample={size}")
    ff(work, "-i", mixed, "-af", loudness(work, mixed) + finish,
       "-ar", RATE, "-c:a", "pcm_s16le", output)


def preview_end(seconds, levels):
    if seconds <= 10:
        return min(10, seconds + .24)
    quiet = max(levels) * .026
    for frame in range(500, 349, -1):
        if max(levels[frame-8:frame]) < quiet:
            return frame / 50
    return 10


def preview(cfg, text, music, folder):
    """Use the production provider and mixer, with at most one synthesis request."""
    if cfg.engine in ("files", "none"):
        raise ValueError("Choose a TTS engine with --voice for the preview")
    if not text.strip() or len(text) > 500:
        raise ValueError("Choose a preview line of 1–500 characters")
    folder = Path(folder).resolve()
    if folder.exists():
        raise ValueError("Choose a fresh --out directory")
    folder.parent.mkdir(parents=True, exist_ok=True)
    preflight(cfg, music)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        work = Path(tmp)
        stage = work / "preview"
        stage.mkdir()
        # A long script must not turn a preview into an unbounded paid request.
        excerpt = " ".join(text.split()[:36])
        raw, duration, marks = record(cfg, excerpt, work, 1)
        duration = preview_end(duration, marks[1])
        mix(work, raw, duration, cfg, music, stage / "preview.wav", preview=True)
        profile = cfg.public()
        if cfg.engine == "elevenlabs":
            # The private preview can pin a chosen voice without storing API keys.
            profile.update(speaker=cfg.speaker, accent="", gender="", age="")
        dump(stage / "voice.json", profile)
        stage.rename(folder)
    return {"preview": str(folder / "preview.wav"), "profile": str(folder / "voice.json"),
            "seconds": round(duration, 3), "disclosure": voice.LANGUAGES[cfg.language]["disclosure"]}
