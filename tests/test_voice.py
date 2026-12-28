"""All online speech tests use fixtures. Real media tests use generated local signals."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import wave
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/brief-to-cut/scripts"))
sys.path.insert(0, str(ROOT))
from studio import audio, cli, editor, models, online, plan, realtime, sampler, voice
from tools.package import package

MEDIA = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


PCM = b"\x00\x10" * 4800


def events(text, pcm=PCM, status="completed"):
    yield json.dumps({"type": "session.created"})
    yield json.dumps({"type": "session.updated"})
    yield json.dumps({"type": "conversation.item.done"})
    yield json.dumps({"type": "response.created", "response": {"id": "r"}})
    for chunk in (pcm[:2400], pcm[2400:]):
        yield json.dumps({"type": "response.output_audio.delta", "response_id": "r",
                          "delta": base64.b64encode(chunk).decode()})
    yield json.dumps({"type": "response.output_audio.done", "response_id": "r"})
    yield json.dumps({"type": "response.output_audio_transcript.done", "response_id": "r",
                      "transcript": text})
    yield json.dumps({"type": "response.done", "response": {"status": status, "id": "r"}})


class VoiceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.target = self.root / "episode"
        self.profile = self.root / "profile.json"
        self.parser = cli.parser()

    def command(self, *args):
        return cli.run(self.parser.parse_args(list(map(str, args))))

    def test_speakers_and_language(self):
        result = self.command("voices", "--voice", "kokoro", "--accent", "British", "--gender", "male")
        self.assertIn("bm_george", [row["speaker"] for row in result])
        for item in result:
            self.assertEqual((item["gender"], item["accent"]), ("male", "british"))
        self.assertEqual(self.command("voices", "--voice", "kokoro", "--lang", "fa"), [])
        self.assertEqual(voice.resolve(voice.Voice(engine="kokoro", language="fr")).speaker, "ff_siwis")
        with self.assertRaisesRegex(ValueError, "No matching"):
            voice.resolve(voice.Voice(engine="kokoro", speaker="af_heart", accent="british"))

    def test_profiles_are_inert(self):
        for bad in [{"engine": "openai"}, {"engine": "elevenlabs"}, {"speed": float("inf")},
                    {"speed": True}, {"music": "/tmp/audio.wav"}, {"language": []},
                    {"api_key": "do not persist"}, {"emotion": "warm"}, {"music_db": -1}]:
            self.profile.write_text(json.dumps(bad))
            with self.subTest(data=bad), patch.object(online, "call") as call, self.assertRaises(ValueError):
                self.command("demo", "--profile", self.profile, "--render", "--out", self.target)
            call.assert_not_called()
            self.assertFalse(self.target.exists())

    def test_language_and_overrides(self):
        plan.dump(self.profile, dict(engine="kokoro", language="pt", speaker="pf_dora", music="glow"))
        args = self.parser.parse_args(["demo", "--profile", str(self.profile), "--speed", "0.91", "--music", "off"])
        cfg, music = voice.options(args)
        self.assertEqual((cfg.language, cfg.speed, cfg.speaker, music), ("pt", .91, "pf_dora", None))
        with self.assertRaisesRegex(ValueError, "must match"):
            voice.options(args, "fr")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "fixture-openai"})
    @patch.object(realtime, "connector")
    def test_openai_directions(self, connector):
        connect = connector.return_value
        socket = connect.return_value.__enter__.return_value
        socket.recv.side_effect = events("WHERE is the moon.")
        cfg = voice.resolve(voice.Voice(engine="openai", accent="british", gender="male",
                                        age="middle_aged", emotion="curious", style="documentary", speed=.92))
        sound, marks = voice.synthesize(cfg, "Where is the moon?", self.root)
        self.assertTrue(sound.exists())
        self.assertIsNone(marks)
        url, = connect.call_args.args
        headers = connect.call_args.kwargs["additional_headers"]
        setup, item, response = [json.loads(c.args[0]) for c in socket.send.call_args_list]
        body = setup["session"]
        self.assertEqual(body["type"], "realtime")
        self.assertEqual(item["item"]["content"], [{"text": "Where is the moon?", "type": "input_text"}])
        self.assertEqual(response, {"type": "response.create", "response": {"output_modalities": ["audio"]}})
        self.assertEqual(url, "wss://api.openai.com/v1/realtime?model=gpt-realtime-2.1-mini")
        self.assertEqual(headers["Authorization"], "Bearer fixture-openai")
        self.assertEqual(body["audio"]["output"], dict(
            voice="cedar", speed=.92, format={"type": "audio/pcm", "rate": 24000}))
        with wave.open(str(sound)) as wav:
            self.assertEqual(wav.getparams()[:4], (1, 2, 24000, 4800))
            self.assertEqual(wav.readframes(4800), PCM)
        for word in ("curious", "british", "middle-aged", "documentary", "English"):
            self.assertIn(word, body["instructions"])
        self.assertNotIn("fixture-openai", json.dumps(cfg.public()))

    def test_persian_transcript_and_mismatches(self):
        socket = MagicMock()
        text = "چرا ۲ درخواست؟"
        socket.recv.side_effect = events("چرا 2 درخواست")
        self.assertEqual(realtime._take(socket, text, "marin", 1, "Read"), PCM)
        for transcript in ("چرا ۳ درخواست؟", "چرا درخواست", "چرا ۲ درخواست؟ تمام.", "", None):
            with self.subTest(transcript=transcript):
                socket.recv.side_effect = events(transcript)
                with self.assertRaisesRegex(realtime.TakeError, "transcript"):
                    realtime._take(socket, text, "marin", 1, "Read")

    @patch.object(realtime, "connector")
    def test_unusable_turns_never_retry_or_write_partial_audio(self, connector):
        connect = connector.return_value
        socket = connect.return_value.__enter__.return_value
        responses = [
            list(events("Read this.", status="cancelled")),
            list(events("Read this.", status="incomplete")),
            list(events("Read this.", status="failed")),
            list(events("Read this.", pcm=b"odd")),
            list(events("Read this.", pcm=b"")),
            list(events("Read this."))[:-1],
            [json.dumps({"type": "error", "message": "do not log this"})],
            [TimeoutError("do not log this")],
        ]
        for n, response in enumerate(responses, 1):
            with self.subTest(attempt=n):
                socket.recv.side_effect = response
                with self.assertRaises((ValueError, RuntimeError)) as caught:
                    realtime.speech("Read this.", "marin", 1, "Narrate", self.target, "test-key")
                self.assertNotIn("do not log this", str(caught.exception))
                self.assertNotIn("test-key", str(caught.exception))
                self.assertFalse(self.target.exists())
                self.assertEqual(connect.call_count, n)

    @patch.dict(sys.modules, {"websockets.sync.client": None})
    def test_voice_library_optional(self):
        self.assertIn({"speaker": "marin"}, self.command("voices", "--voice", "openai"))
        with self.assertRaisesRegex(ValueError, "websockets"):
            realtime.connector()
        with self.assertRaisesRegex(ValueError, "Unknown OpenAI voice"):
            voice.resolve(voice.Voice(engine="openai", speaker="nova"))

    @patch.dict(os.environ, {"OPENAI_API_KEY": "fixture"})
    @patch.object(realtime, "connector")
    def test_mismatch_reports_take_without_script(self, connector):
        socket = connector.return_value.return_value.__enter__.return_value
        socket.recv.side_effect = events("wrong words")
        with self.assertRaisesRegex(ValueError, "take 3") as caught:
            audio.record(voice.Voice(engine="openai", speaker="marin"), "private text", self.root, 3)
        self.assertNotIn("private text", str(caught.exception))
        self.assertNotIn("wrong words", str(caught.exception))

    @patch.dict(os.environ, {"ELEVENLABS_API_KEY": "fixture-eleven"})
    @patch.object(online, "call")
    def test_elevenlabs_match_and_timestamps(self, call):
        text = "One. Two."
        times = [i/10 for i in range(len(text))]
        marks = dict(characters=list(text), character_start_times_seconds=times)
        entries = [dict(name="A", voice_id="Wrong", labels={"accent": "american"}),
                   dict(name="B", voice_id="Right", labels={"accent": "British", "gender": "male"})]
        call.side_effect = [({"voices": entries}, None),
                            ({"audio_base64": base64.b64encode(b"mp3").decode(), "alignment": marks}, None)]
        cfg = voice.resolve(voice.Voice(engine="elevenlabs", accent="british", gender="male"))
        self.assertEqual(cfg.speaker, "Right")
        self.assertEqual(cfg.public()["speaker"], "")
        path, result = voice.synthesize(cfg, text, self.root)
        self.assertIn("/Right/with-timestamps", call.call_args.args[0])
        self.assertEqual(call.call_args.args[2]["language_code"], "en")
        self.assertEqual(path.read_bytes(), b"mp3")
        self.assertEqual(audio.boundaries(text, [(0, 1), (1, 2)], (1, [.6]*50, result)),
                         ([0, .5, 1], "provider"))
        marks["character_start_times_seconds"][0] = 4
        self.assertEqual(audio.boundaries(text, [(0, 1), (1, 2)], (1, [.6]*50, marks))[1],
                         "audio-estimate")

    def test_pause_alignment(self):
        text = "Wait. Listen."
        levels = [.25]*39 + [0.0]*8 + [.25]*53
        stamps, method = audio.boundaries(text, [(0, 1), (1, 2)], (2, levels, None))
        self.assertEqual(method, "audio-estimate")
        self.assertTrue(.81 <= stamps[1] <= .9)
        self.assertEqual(audio.preview_end(12, [.4]*450 + [0.0]*10 + [.4]*140), 9.2)

    @patch.object(shutil, "which", return_value="/test")
    @patch.object(subprocess, "check_output", return_value="Daniel    en_GB  # Hello\nAlva    sv_SE   # Hej\n")
    def test_locales(self, output, which):
        self.assertEqual(voice.resolve(voice.Voice(engine="say", language="sv")).speaker, "Alva")
        self.assertEqual(voice.resolve(voice.Voice(engine="say", accent="british")).speaker, "Daniel")
        self.assertEqual(voice.resolve(voice.Voice(engine="espeak", language="fa")).speaker, "fa")
        with self.assertRaises(ValueError):
            voice.resolve(voice.Voice(engine="say", language="fa"))

    def test_studio_archive(self):
        with patch.object(online, "call", side_effect=AssertionError):
            result = sampler.write(self.root / "picker.html")
        page = Path(result["studio"]).read_text(encoding="utf-8")
        self.assertEqual(result["samples"], 9)
        script = re.search(r"<script>(.*?)</script>", page, re.S)[1]
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("sha256-" + digest, page)
        self.assertNotIn("{{script}}", page)
        self.assertEqual(page.count("data:audio/mpeg;base64,"), 10)
        plugin = self.root / "plugin.zip"
        package(plugin)
        with ZipFile(plugin) as archive:
            self.assertFalse(any(f.endswith((".onnx", ".bin", "voice.json")) for f in archive.namelist()))
            archive.extractall(self.root)
        sub = self.root / "skills/brief-to-cut/scripts/agent.py"
        subprocess.run([sys.executable, "-B", str(sub), "studio", "--out", str(self.root / "new.html")],
                       capture_output=True, check=True)
        self.assertEqual(page, (self.root / "new.html").read_text(encoding="utf-8"))

    def test_model_verification(self):
        data = b"example model"
        with patch.object(models, "directory", return_value=self.root), \
             patch.object(models, "FILES", {"demo": hashlib.sha256(data).hexdigest()}), \
             patch.object(models, "urlopen", side_effect=[io.BytesIO(b"bad"), io.BytesIO(data)]) as fetch:
            with self.assertRaisesRegex(ValueError, "checksum"):
                models.install()
            self.assertFalse((self.root / "demo").exists())
            models.install()
            models.install()
            self.assertEqual((self.root / "demo").read_bytes(), data)
            self.assertEqual(fetch.call_count, 2)

    def signal(self, name, seconds=1.5, frequency=340):
        target = self.root / name
        audio.ff(self.root, "-f", "lavfi", "-i", f"sine=frequency={frequency}:duration={seconds}", target)
        return target

    @unittest.skipUnless(MEDIA, "FFmpeg missing")
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    @patch.object(realtime, "connector")
    def test_preview_mix_and_reuse(self, connector):
        call = connector.return_value
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                       "sine=frequency=340:duration=12", "-ar", "24000", "-f", "s16le", "-"])
        call.return_value.__enter__.return_value.recv.side_effect = events("Hello", pcm)
        out = self.command("preview", "--text", "Hello", "--voice", "openai", "--accent", "australian",
                           "--music", "glow", "--emotion", "warm", "--out", self.target)
        with wave.open(out["preview"], "rb") as wav:
            self.assertEqual((wav.getnchannels(), wav.getframerate()), (2, 48000))
            self.assertAlmostEqual(wav.getnframes()/48000, 10, places=2)
        self.assertNotIn("test-key", Path(out["profile"]).read_text())
        cfg, _ = voice.options(self.parser.parse_args(["demo", "--voice", "openai", "--profile", out["profile"]]))
        self.assertEqual((cfg.accent, cfg.emotion, cfg.music), ("australian", "warm", "glow"))
        self.assertEqual(call.call_count, 1)
        with self.assertRaises(ValueError):
            self.command("preview", "--voice", "openai", "--out", self.target)
        self.assertEqual(call.call_count, 1)

    @unittest.skipUnless(MEDIA, "FFmpeg missing")
    def test_narration_stem_music_and_sync(self):
        sample = plan.load(editor.example("sv"))
        sample["scenes"] = sample["scenes"][:2]
        data = self.root / "plan.json"
        plan.dump(data, sample)
        self.signal("01.wav")
        self.signal("02.wav", 1.15)
        loop = self.signal("loop.wav", .75, 120)
        with patch.object(online, "call", side_effect=AssertionError):
            self.command("build", data, "--voice", "files", "--assets", self.root, "--music", loop,
                         "--render", "--out", self.target)
        report = plan.load(self.target / "report.json")
        self.assertEqual(report["music"], "custom")
        self.assertNotIn(str(loop), (self.target / "voice.json").read_text())
        self.assertIn("narration.wav", (self.target / "index.html").read_text(encoding="utf-8"))
        with wave.open(str(self.target / "narration.wav"), "rb") as wav:
            self.assertAlmostEqual(wav.getnframes()/48000, report["duration"], places=2)
        streams = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json",
                                                      str(self.target / "video.mp4")]))["streams"]
        self.assertEqual(streams[1]["channels"], 2)
        self.assertLess(abs(float(streams[0]["duration"]) - float(streams[1]["duration"])), .05)
        self.assertAlmostEqual(editor.cues(self.target / "captions.srt")[-1][1], report["duration"], places=2)

    @unittest.skipUnless(MEDIA, "FFmpeg missing")
    def test_silent_voice_is_rejected(self):
        self.signal("01.wav", 1, 0)
        cfg = voice.Voice(engine="files")
        with self.assertRaisesRegex(ValueError, "silent"):
            audio.record(cfg, "Empty take", self.root, 1, self.root)
