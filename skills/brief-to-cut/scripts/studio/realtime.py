"""One isolated OpenAI Realtime turn per narration take. Never retry a paid turn."""

import base64
import json
import time
import wave

from .editor import words
from .presets import TTS_MODEL

RATE = 24000
URL = f"wss://api.openai.com/v1/realtime?model={TTS_MODEL}"


def connector():
    # Keep the optional dependency out of local renders, imports and voice listings.
    try:
        from websockets.sync.client import connect
    except ImportError:
        raise ValueError(
            'Install the optional voice client with python -m pip install "websockets>=14.2,<17"'
        ) from None
    return connect


class TakeError(ValueError):
    """Report only local diagnostics. Provider events may contain the script or credentials."""


def _take(socket, text, speaker, speed, instructions):
    deadline = time.monotonic() + 180

    def receive():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError
        event = json.loads(socket.recv(timeout=min(remaining, 45)))
        if event["type"] == "error":
            raise TakeError("Realtime rejected the request. Check model access, voice and quota.")
        return event

    def send(kind, **fields):
        socket.send(json.dumps(dict(type=kind, **fields), ensure_ascii=False))

    if receive()["type"] != "session.created":
        raise TakeError("Realtime session did not start")
    output = {
        "format": {"type": "audio/pcm", "rate": RATE},
        "voice": speaker,
        "speed": speed,
    }
    send(
        "session.update",
        session={
            "type": "realtime",
            "instructions": instructions,
            "output_modalities": ["audio"],
            "audio": {"output": output},
        },
    )
    if receive()["type"] != "session.updated":
        raise TakeError("Realtime did not confirm the requested voice settings")
    send(
        "conversation.item.create",
        item={
            "type": "message",
            "role": "user",
            "content": [{"type": "input_text", "text": text}],
        },
    )
    send("response.create", response={"output_modalities": ["audio"]})

    pcm = bytearray()
    transcript = None
    audio_done = False
    response_id = None
    while True:
        event = receive()
        kind = event["type"]
        if kind == "response.created":
            if response_id is not None:
                raise TakeError("Unexpected second voice response")
            response_id = event["response"]["id"]
        elif kind == "response.done":
            result = event["response"]
            if not response_id or result["id"] != response_id or result["status"] != "completed":
                raise TakeError("Incomplete voice response. Check usage before trying again.")
            break
        elif kind.startswith("response.output_audio"):
            if not response_id or event["response_id"] != response_id:
                raise TakeError("Unexpected voice response ID")
            if kind == "response.output_audio.delta":
                if audio_done:
                    raise TakeError("Unexpected extra audio")
                pcm.extend(base64.b64decode(event["delta"], validate=True))
                if len(pcm) > 180 * RATE * 2:
                    raise TakeError("Narration exceeds 180 seconds per take")
            elif kind == "response.output_audio.done":
                audio_done = True
            elif kind == "response.output_audio_transcript.done":
                if transcript is not None:
                    raise TakeError("Unexpected extra transcript")
                transcript = event["transcript"]
    if not audio_done or not pcm or len(pcm) % 2:
        raise TakeError("Incomplete PCM audio from Realtime")
    spoken = words(transcript) if isinstance(transcript, str) else []
    if not spoken or spoken != words(text):
        raise TakeError(
            "Realtime transcript missing or different from the script. Check names and spell "
            "out numbers or use recorded speech. No automatic retry."
        )
    return pcm


def speech(text, speaker, speed, instructions, path, key):
    connect = connector()
    try:
        with connect(
            URL,
            additional_headers={"Authorization": "Bearer " + key},
            open_timeout=15,
            close_timeout=5,
            max_size=2**21,
        ) as socket:
            pcm = _take(socket, text, speaker, speed, instructions)
    except TakeError:
        raise
    except Exception:  # noqa: BLE001 - never echo third-party connection diagnostics
        # Never pass through a handshake error, raw response body or partial transcript.
        raise RuntimeError(
            "Realtime connection or audio failed. Check access and usage before retrying."
        ) from None
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        stream.writeframes(pcm)
