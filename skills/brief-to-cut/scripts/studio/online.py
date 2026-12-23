"""Opt-in network requests. The channel connector manages desktop authorization."""
import base64
import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from html import unescape
from urllib.parse import urlencode, urlsplit

from .presets import FLARE, SUNBURST, TTS_MODEL
from .plan import SCHEMA, SHOT_RULES, api_schema, convert_api, validate


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def secret(name):
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Set {name} in your environment")
    return value


def call(url, headers, body=None, method=None, length=None, binary=False):
    if isinstance(body, dict):
        body = json.dumps(body).encode()
        headers = {**headers, "Content-Type": "application/json"}
    if length is not None:
        headers = {**headers, "Content-Length": str(length)}
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=300) as res:
            data = res.read()
            return (data if binary else (json.loads(data) if data else {})), res.headers.get("Location")
    except urllib.error.HTTPError as ex:
        # Never print a signed upload URL, key, prompt or raw remote error body.
        raise RuntimeError(f"{urlsplit(url).hostname} returned HTTP {ex.code}. "
                           "Check permissions, request format, access and quotas.") from None
    except (OSError, ValueError):
        raise RuntimeError(f"Invalid response or connection failure at {urlsplit(url).hostname}") from None


def discover(query, days, region, language, limit):
    if not 1 <= days <= 365 or not 1 <= limit <= 50 or not re.fullmatch("[A-Z]{2}", region):
        raise ValueError("Use 1-365 days, 1-50 results and a two-letter region such as SE")
    since = datetime.now(timezone.utc) - timedelta(days=days)
    params = dict(q=query, part="snippet", type="video", order="viewCount", regionCode=region,
                  relevanceLanguage=language, maxResults=limit,
                  publishedAfter=since.strftime("%Y-%m-%dT%H:%M:%SZ"))
    res, _ = call("https://www.googleapis.com/youtube/v3/search?" + urlencode(params),
                  {"X-Goog-Api-Key": secret("YOUTUBE_API_KEY")})
    videos = []
    for item in res["items"]:
        snippet = item["snippet"]
        vid = item["id"]["videoId"]
        videos.append(dict(title=unescape(snippet["title"]), channel=snippet["channelTitle"],
                           published=snippet["publishedAt"], url="https://www.youtube.com/watch?v=" + vid))
    return {"source": "YouTube", "query": query, "order": "viewCount", "videos": videos}


def openai(path, payload):
    token = secret("OPENAI_API_KEY")
    return call("https://api.openai.com/v1/" + path, {"Authorization": f"Bearer {token}"}, payload)[0]


def generate(request, model, directed=False, *, effort=None):
    if directed:
        request += SHOT_RULES
    spec = dict(type="json_schema", name="storyboard", strict=True, schema=api_schema() if directed else SCHEMA)
    payload = dict(model=model, input=request, store=False, text={"format": spec})
    if effort:
        payload["reasoning"] = {"effort": effort}
    data = openai("responses", payload)
    for item in data.get("output", []):
        for chunk in item.get("content", []):
            if chunk.get("type") == "output_text":
                raw = json.loads(chunk["text"])
                plan = convert_api(raw) if directed else validate(raw)
                supplied = set(re.findall(r'https://[^\s"<>\\]+', request))
                if not set(plan["sources"]) <= supplied:
                    raise ValueError("Generated source missing from input. Review the brief.")
                return plan
    raise ValueError("No storyboard returned. Review your brief or model access.")


def speech(text, speaker, speed, instructions, path):
    payload = dict(model=TTS_MODEL, input=text, voice=speaker,
                   instructions=instructions, speed=speed, response_format="wav")
    audio, _ = call("https://api.openai.com/v1/audio/speech",
                    {"Authorization": "Bearer " + secret("OPENAI_API_KEY")}, payload, binary=True)
    if not audio.startswith(b"RIFF") or audio[8:12] != b"WAVE":
        raise ValueError("OpenAI did not return WAV audio")
    path.write_bytes(audio)


def voices(accent, gender, age):
    filters = {k: v for k, v in dict(accent=accent, gender=gender, age=age).items() if v}
    query = urlencode(dict(page_size=100, **filters))
    data, _ = call("https://api.elevenlabs.io/v2/voices?" + query,
                   {"xi-api-key": secret("ELEVENLABS_API_KEY")})
    results = []
    for item in data["voices"]:
        labels = item.get("labels") or {}
        if all(str(labels.get(k, "")).lower() == v for k, v in filters.items()):
            results.append(dict(speaker=item["voice_id"], name=item["name"],
                                **{k: labels.get(k) for k in ("accent", "age", "gender", "language")}))
    return results


def speak(text, language, path, speaker, speed):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", speaker):
        raise ValueError("Invalid voice ID")
    data, _ = call(f"https://api.elevenlabs.io/v1/text-to-speech/{speaker}/with-timestamps"
                   "?output_format=mp3_44100_128", {"xi-api-key": secret("ELEVENLABS_API_KEY")},
                   dict(model_id="eleven_v3", text=text, language_code=language,
                        voice_settings={"speed": speed}))
    audio = base64.b64decode(data["audio_base64"], validate=True)
    if not audio:
        raise ValueError("Empty TTS response")
    path.write_bytes(audio)
    return data.get("alignment")


def illustrate(plan, folder, model, *, quality=None):
    size = "1024x1536" if plan["format"] != "wide" else "1536x1024"
    if model in (FLARE, SUNBURST):
        size = "1536x864" if plan["format"] == "wide" else "864x1536"
    folder.mkdir(parents=True, exist_ok=True)
    for i, scene in enumerate(plan["scenes"], 1):
        shot = scene.get("shot", {})
        if shot.get("kind", "media") != "media" or "file" in shot:
            continue
        output = folder / f"{i:02}.png"
        if output.exists():
            continue
        from .director import ART
        look = plan.get("direction", {}).get("look")
        prompt = (ART.get(look, ART["cinematic"]) + " "
                  "Keep subject centered and lower third clear. No typography or logos. " + scene["visual"])
        payload = dict(prompt=prompt, model=model, size=size, n=1)
        if quality:
            payload["quality"] = quality
        data = openai("images/generations", payload)
        image = base64.b64decode(data["data"][0]["b64_json"], validate=True)
        if not image.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Expected a PNG image")
        with output.open("xb") as file:
            file.write(image)


def _inspect_upload(folder, settings):
    from .plan import load
    report = load(folder / "report.json") if (folder / "report.json").is_file() else {}
    if report.get("visuals") == "layout preview only":
        raise ValueError("A layout preview has missing media. Supply the shots and render again.")
    metadata = load(folder / "metadata.json")
    if len(metadata["description"].encode()) > 5000:
        raise ValueError("Shorten the upload description to 5,000 bytes. Keep all required credits.")
    if report.get("duration", 0) > 43200:
        raise ValueError("Split videos over 12 hours before uploading to YouTube")
    body = {"snippet": metadata, "status": settings}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode())
    imported = hashlib.sha256() if report.get("visuals") == "imported MP4" else None
    with (folder / "video.mp4").open("rb") as file:
        original = os.fstat(file.fileno())
        if original.st_size > 256 * 1024**3:
            raise ValueError("Split or compress files over 256 GiB before uploading to YouTube")
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
            if imported:
                imported.update(chunk)
    if imported and imported.hexdigest() != report.get("sha256"):
        raise ValueError("The imported MP4 changed. Verify it again in a fresh slot.")
    return body, digest.hexdigest()[:16], original


def review(folder, settings):
    body, fingerprint, _ = _inspect_upload(folder, settings)
    return body, fingerprint


def check_publish(settings):
    if "publishAt" in settings:
        when = datetime.fromisoformat(settings["publishAt"].replace("Z", "+00:00"))
        if settings["privacyStatus"] != "private" or not when.tzinfo or when <= datetime.now(timezone.utc):
            raise ValueError("Scheduling requires a private video and a future publication time")


def upload(folder, settings, approval, *, token=None):
    video = folder / "video.mp4"
    body, fingerprint, original = _inspect_upload(folder, settings)
    if not approval:
        return {"preview": body, "approval": fingerprint, "uploaded": False}
    if approval != fingerprint:
        raise ValueError("Review again. Video, metadata or upload settings changed.")
    check_publish(settings)
    token = token or secret("YOUTUBE_OAUTH_TOKEN")
    size = original.st_size
    auth = {"Authorization": f"Bearer {token}"}
    url = ("https://youtube.googleapis.com/upload/youtube/v3/videos?"
           "part=snippet,status&uploadType=resumable&notifySubscribers=false")
    # Keep a marker even on ambiguous failures. Review Studio before retrying.
    with (folder / "upload.lock").open("x") as lock:
        lock.write(fingerprint)
    _, location = call(url, {**auth, "X-Upload-Content-Length": str(size),
                             "X-Upload-Content-Type": "video/mp4"}, body)
    target = urlsplit(location or "")
    if target.scheme != "https" or target.netloc not in {"www.googleapis.com", "youtube.googleapis.com"}:
        raise ValueError("Unexpected upload location. Stopped before sending media.")
    check_publish(settings)
    with video.open("rb") as file:
        current = os.fstat(file.fileno())
        if (not os.path.samestat(original, current) or current.st_size != size
                or current.st_mtime_ns != original.st_mtime_ns):
            raise ValueError("Video changed while connecting. Check Studio before retrying.")
        result, _ = call(location, {**auth, "Content-Type": "video/mp4"}, file, "PUT", size)
    return {"uploaded": True, "url": "https://youtu.be/" + result["id"],
            "privacy": result.get("status", {}).get("privacyStatus", "verify in Studio"),
            "publishAt": result.get("status", {}).get("publishAt")}
