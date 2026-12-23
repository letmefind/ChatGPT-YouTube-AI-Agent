"""All tests run without keys. No live uploads or billable calls."""
import base64
import hashlib
import json
import re
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/brief-to-cut/scripts"))
sys.path.insert(0, str(ROOT))
from studio import bundle, cli, editor, media, online, plan, voice
from tools.package import package


class AgentTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dest = self.root / "episode"
        self.sample = plan.load(editor.REF / "example.json")
        self.opts = {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                     "containsSyntheticMedia": False}

    def test_persian(self):
        self.assertEqual(len(editor.FORMULAS), 21)
        line = "چرا تماس تو در ۳۰ ثانیه اول گیر می‌کند؟"
        self.assertEqual(editor.hook(line)["formula"], "The Question")
        self.assertEqual(editor.hook(line)["properties"]["brevity"], 100)
        self.assertIn("اینترنت", editor.pairing("چرا اینترنت کند است؟", "اينترنت کند")["issues"][0])
        self.assertEqual(editor.hook(line)["score"], editor.hook(line.replace("۳۰", "30"))["score"])

    def test_examples(self):
        self.assertEqual(set(editor.LANGUAGES), {"en", "es", "de", "fr", "pt", "sv", "ar", "fa"})
        for lang, labels in editor.LANGUAGES.items():
            with self.subTest(lang=lang):
                out = self.root / lang
                with patch.object(online, "call", side_effect=AssertionError):
                    cli.run(cli.parser().parse_args(["demo", "--lang", lang, "--out", str(out)]))
                captions = editor.cues(out / "captions.srt")
                self.assertGreater(len(captions), 5)
                self.assertAlmostEqual(captions[-1][1], plan.load(out / "report.json")["duration"], places=2)
                self.assertEqual(plan.load(out / "plan.json")["language"], lang)
                page = (out / "index.html").read_text(encoding="utf-8")
                direction = "rtl" if lang in {"fa", "ar"} else "ltr"
                self.assertIn(f'<html lang="{lang}" dir="{direction}">', page)
                self.assertIn(labels["shots"], page)
                self.assertIn(labels["captions"], page)
                self.assertEqual(page.count("<article "), 5)
                for image in re.findall(r'data-image="([^"]+)"', page):
                    self.assertTrue((out / image).is_file())
                raw = re.search(r'<script type="text/javascript">(.*?)</script>', page, re.S)[1]
                digest = base64.b64encode(hashlib.sha256(raw.encode()).digest()).decode()
                self.assertIn(f"script-src 'sha256-{digest}'", page)
                story = plan.load(out / "plan.json")
                expected = " ".join(s["narration"] for s in story["scenes"])
                self.assertEqual(" ".join(line for a, b, line in captions), expected)
                self.assertFalse((out / "video.mp4").exists())
                with self.assertRaises(ValueError):
                    bundle.build(self.sample, out)

    def test_language_handoff(self):
        self.assertEqual(voice.options(cli.parser().parse_args(["demo"]))[0].language, "en")
        for code, labels in editor.LANGUAGES.items():
            with self.subTest(code=code):
                request = plan.prompt("Portraits", code, "short", "")
                self.assertIn(labels["name"], request)
                sample = plan.load(editor.example(code))
                self.assertIn(sample["title"], plan.handoff(request, code))
                self.assertIn(code, plan.SCHEMA["properties"]["language"]["enum"])
                self.assertIn(code, editor.LEXICON)
                self.assertIn(code, editor.FILLERS)

    def test_local_checks(self):
        self.assertEqual(editor.edit([(0, 1, "ähm")], "de"), [("filler", 0, 1)])
        self.assertEqual(editor.edit([(0, 1, "ähm")], "en"), [])
        self.assertEqual(editor.edit([(0, 1, "يعني")], "ar"), [("filler", 0, 1)])
        self.assertEqual(editor.pairing("Le phare", "Le ciel", "fr")["issues"], [])
        self.assertEqual(editor.hook("¿Cómo lo ves?", "es")["formula"], "The Question")

    def test_caption_breaks(self):
        words = "Try this now. Keep the camera still while you zoom.".split()
        self.assertEqual(list(media.phrases(words)), [(0, 3), (3, 10)])
        self.assertEqual(media.wrap("Change your position".split(), 16), ["Change your", "position"])
        words = "Pourquoi la lune paraît petite sur vos photos ?".split()
        self.assertTrue(all(words[i] != "?" for i, j in media.phrases(words)))

    def test_escape_and_invalid_source(self):
        self.sample["angle"] = "<script>unsafe()</script>"
        bundle.build(self.sample, self.dest)
        self.assertNotIn("<script>", (self.dest / "index.html").read_text(encoding="utf-8"))
        self.sample["sources"] = ["javascript:alert(1)"]
        with self.assertRaises(ValueError):
            plan.validate(self.sample)

    def test_outliers(self):
        rows = [dict(title="trial", channel="A", views=n) for n in (100, 120, 80, 110, 1100)]
        result = editor.rank(rows + [dict(title="other", channel="B", views=2000)])
        self.assertEqual(result["skipped"], ["B"])
        self.assertEqual(result["ranked"][0]["multiple"], 10)

    def test_edit_and_chapters(self):
        path = self.root / "sample.vtt"
        path.write_text("WEBVTT\n\n00:00.000 --> 00:04.000\nیک دو سه\n\n"
                        "00:05.000 --> 00:06.000\nاوم\n\n00:12.000 --> 00:19.000\nیک دو سه\n\n"
                        "00:23.000 --> 00:35.000\nموضوع بعدی\n", encoding="utf-8")
        data = editor.cues(path)
        self.assertEqual({cut[0] for cut in editor.edit(data)}, {"gap", "restart", "filler"})
        self.assertEqual(len(editor.chapters(data)), 3)
        self.assertFalse(editor.chapters(data[:3]))

    def test_retention_short_axis(self):
        path = self.root / "data.csv"
        path.write_text("position,audience\n0,100\n20,82\n40,80\n60,78\n")
        report = editor.retention(path, "seconds", None, [(0, 15, "intro")])
        self.assertEqual(report["opening"]["points"], 18)
        self.assertEqual(report["largest_drops"][0]["spoken"], "intro")
        self.assertEqual(editor.retention(path, "percent", 50)["opening"]["points"], 22)
        with self.assertRaises(ValueError):
            editor.retention(path, "percent", None)
        path.write_text("0,100\n0,90\n")
        with self.assertRaises(ValueError):
            editor.retention(path, "seconds", None)

    @patch.dict(os.environ, {"YOUTUBE_API_KEY": "test-key"})
    @patch.object(online, "call")
    def test_discovery(self, call):
        call.return_value = ({"items": [{"id": {"videoId": "test"}, "snippet": {
            "title": "A &amp; B", "publishedAt": "2026-01-01", "channelTitle": "C"}}]}, None)
        found = online.discover("home network", 3, "SE", "en", 3)
        self.assertEqual(found["videos"][0]["title"], "A & B")
        self.assertIn("order=viewCount", call.call_args.args[0])
        self.assertNotIn("test-key", call.call_args.args[0])

    @patch.object(online, "openai")
    def test_generation(self, api):
        def answer():
            return {"output": [{"content": [{"type": "output_text", "text": json.dumps(self.sample)}]}]}
        api.return_value = answer()
        self.assertEqual(online.generate("topic", "test"), self.sample)
        self.assertTrue(api.call_args.args[1]["text"]["format"]["strict"])
        self.sample["sources"] = ["https://example.com/unknown"]
        api.return_value = answer()
        with self.assertRaises(ValueError):
            online.generate("topic", "test")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "fake"})
    @patch.object(online, "generate")
    @patch.object(online, "discover")
    @patch.object(shutil, "which", return_value="/test")
    def test_repeated_title_stops(self, which, discover, generate):
        discover.return_value = {"videos": [{"title": self.sample["title"]}]}
        generate.return_value = self.sample
        with self.assertRaisesRegex(ValueError, "repeated"):
            cli.run(cli.parser().parse_args(["produce", "topic", "--research", "--out", str(self.dest)]))

    def preview(self):
        bundle.build(self.sample, self.dest)
        (self.dest / "video.mp4").write_bytes(b"test media")
        return online.upload(self.dest, self.opts, None)["approval"]

    @patch.object(online, "call")
    def test_stale_approval(self, call):
        code = self.preview()
        with self.assertRaises(ValueError):
            online.upload(self.dest, {**self.opts, "privacyStatus": "public"}, code)
        (self.dest / "video.mp4").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            online.upload(self.dest, self.opts, code)
        call.assert_not_called()

    @patch.dict(os.environ, {"YOUTUBE_OAUTH_TOKEN": "fake"})
    @patch.object(online, "call")
    def test_upload_and_duplicate(self, call):
        code = self.preview()
        call.side_effect = [({}, "https://www.googleapis.com/upload/test"), ({"id": "test"}, None)]
        self.assertTrue(online.upload(self.dest, self.opts, code)["uploaded"])
        with self.assertRaises(FileExistsError):
            online.upload(self.dest, self.opts, code)
        self.assertEqual(call.call_count, 2)

    @patch.dict(os.environ, {"YOUTUBE_OAUTH_TOKEN": "fake"})
    @patch.object(online, "call", return_value=({}, "https://example.org"))
    def test_bad_destination(self, call):
        with self.assertRaisesRegex(ValueError, "Unexpected upload"):
            online.upload(self.dest, self.opts, self.preview())
        self.assertEqual(call.call_count, 1)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test", "YOUTUBE_API_KEY": "test",
                             "ELEVENLABS_API_KEY": "test", "ELEVENLABS_VOICE_ID": "TestVoice"})
    @patch.object(online, "call")
    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg missing")
    @unittest.skipUnless(shutil.which("node") and
                         (ROOT / "skills/brief-to-cut/scripts/node_modules/@napi-rs/canvas").exists(),
                         "Run npm ci in skills/brief-to-cut/scripts for directed renders")
    def test_produce_with_simulated_services(self, call):
        self.sample["scenes"] = self.sample["scenes"][:1]
        answer = {"output": [{"content": [{"type": "output_text", "text": json.dumps(self.sample)}]}]}
        discovery = {"items": [{"id": {"videoId": "test"}, "snippet": {
            "title": "Fast broadband", "publishedAt": "2026-01-01", "channelTitle": "C"}}]}
        png = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=navy",
                                       "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"])
        mp3 = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                       "sine=frequency=440:duration=1", "-f", "mp3", "-"])
        image = {"data": [{"b64_json": base64.b64encode(png).decode()}]}
        call.side_effect = [(discovery, None), (answer, None), (image, None), ({"audio_base64": base64.b64encode(mp3).decode()}, None)]
        result = cli.run(cli.parser().parse_args(["produce", "Wi-Fi", "--research", "--images",
                                                 "--voice", "elevenlabs", "--out", str(self.dest)]))
        self.assertTrue(result["rendered"])
        self.assertEqual(call.call_count, 4)
        self.assertIn("Fast broadband", call.call_args_list[1].args[2]["input"])
        self.assertTrue((self.dest / "review/video.mp4").exists())
        self.assertFalse((self.dest / "review/upload.lock").exists())

    def test_plugin_archive(self):
        path = self.root / "test.zip"
        package(path)
        with ZipFile(path) as archive:
            archive.extractall(self.root)
        manifest = plan.load(self.root / "plugin.json")
        name = manifest["name"]
        self.assertEqual(name, "brief-to-cut")
        self.assertIn("ChatGPT skill for YouTube creators", manifest["description"])
        self.assertIn("chatgpt", manifest["keywords"])
        interface = manifest["extensions"]["com.openai"]["interface"]
        self.assertTrue((self.root / interface["logo"]).is_file())
        self.assertEqual(interface["displayName"], "Brief to Cut")
        skill = self.root / "skills" / name
        self.assertIn("name: " + name, (skill / "SKILL.md").read_text(encoding="utf-8"))
        subprocess.run([sys.executable, "-B", str(skill / "scripts/agent.py"),
                        "demo", "--out", str(self.dest)], capture_output=True, check=True)
        self.assertTrue((self.dest / "index.html").is_file())
        self.assertTrue((self.dest / "05.jpg").is_file())
        for lang in editor.LANGUAGES:
            self.assertTrue((skill / "references" / editor.example(lang).name).is_file())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg missing")
    def test_render(self):
        self.sample["scenes"] = self.sample["scenes"][:1]
        bundle.build(self.sample, self.dest, True)
        raw = subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json",
                                       str(self.dest / "video.mp4")])
        streams = json.loads(raw)["streams"]
        video = streams[0]
        self.assertEqual((video["codec_name"], video["width"], video["height"]), ("h264", 720, 1280))
        self.assertEqual(streams[1]["codec_name"], "aac")
        self.assertGreater((self.dest / "thumbnail.jpg").stat().st_size, 1000)
