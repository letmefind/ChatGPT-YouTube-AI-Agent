"""Exercise the API wiring with local fixtures. Never spend credits or contact a channel."""

import base64
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/brief-to-cut/scripts"))
from studio import calendar_plan, channel, channel_auth, cli, editor, online, plan, presets
from studio import import_video


class AutomationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.queue = self.root / "channel"
        self.job = self.queue / "001-main"
        self.start = datetime(2031, 1, 1, 12, tzinfo=timezone.utc)
        self.mock(channel, "now", return_value=self.start)
        self.mock(channel_auth, "HOME", new=self.root / "account")
        self.network = self.mock(online, "call", side_effect=AssertionError("unexpected network"))
        self.invoke(
            "channel", "init", "How do ships float?", "--out", self.queue, "--start", "2031-01-01"
        )
        self.sample = plan.load(editor.example("en"))
        self.sample["format"] = "wide"

    def mock(self, target, key, **options):
        op = patch.object(target, key, **options)
        self.addCleanup(op.stop)
        return op.start()

    def invoke(self, *args):
        return cli.run(cli.parser().parse_args(list(map(str, args))))

    def tick(self, *flags):
        return self.invoke("channel", "tick", self.queue, "--job", "001-main", "--build", *flags)[
            "001-main"
        ]

    def test_api_flags_never_inferred(self):
        catalog = self.invoke("models")
        self.assertEqual(catalog["api_default"], "economy")
        self.assertEqual(len(catalog["api_presets"]), 3)
        self.assertIn("waiting for plan", self.tick("--preset", "quality"))
        self.invoke("draft", "Why?", "--preset", "quality", "--out", self.root / "prompt.md")
        self.assertFalse((self.job / "attempt.json").exists())
        self.network.assert_not_called()
        config = plan.load(self.queue / "schedule.json")
        with self.assertRaises(ValueError):
            calendar_plan.jobs(dict(config, paid_draft=True))

    def test_api_selectors_and_custom_ids(self):
        for command in (
            ["draft", "T", "--out", "result"],
            ["produce", "T", "--out", "result"],
            ["channel", "watch", "Q", "--build"],
            ["channel", "tick", "Q", "--build"],
        ):
            args = cli.parser().parse_args(command)
            self.assertEqual(presets.select(args, "wide").model, "gpt-6.1-terra")
            args = cli.parser().parse_args(command + ["--preset", "auto"])
            self.assertEqual(presets.select(args, "wide"), presets.PROFILES["quality"])
            self.assertEqual(presets.select(args, "vertical"), presets.PROFILES["quality"])
            self.assertEqual(presets.select(args, "short"), presets.PROFILES["balanced"])
            custom = cli.parser().parse_args(command + ["--model", "custom"])
            self.assertIsNone(presets.select(custom, "short").effort)
            self.assertEqual(presets.select(custom, "wide").model, "custom")

    def test_long_form_effort_on_every_section(self):
        def answer(endpoint, payload):
            self.assertEqual(endpoint, "responses")
            self.assertEqual(payload["reasoning"], {"effort": "high"})
            self.assertEqual(payload["model"], "gpt-6.3-astra")
            self.assertTrue(payload["text"]["format"]["strict"])
            story = dict(self.sample, scenes=[self.sample["scenes"][api.call_count - 1]])
            return {"output": [{"content": [{"type": "output_text", "text": json.dumps(story)}]}]}

        api = self.mock(online, "openai", side_effect=answer)
        self.invoke(
            "draft",
            "Ships",
            "--ai",
            "--preset",
            "auto",
            "--duration",
            "480",
            "--out",
            self.root / "plan.json",
        )
        self.assertEqual(api.call_count, 4)
        self.assertEqual(len(plan.load(self.root / "plan.json")["scenes"]), 4)

    def test_next_section_gets_opening_and_previous_visual(self):
        scenes = self.sample["scenes"]
        parts = [dict(self.sample, scenes=[s]) for s in scenes[:4]]
        api = self.mock(online, "generate", side_effect=parts)
        self.invoke("draft", "Ships", "--ai", "--duration", "480",
                    "--out", self.root / "plan.json")
        for i, call in enumerate(api.call_args_list):
            context = json.loads(call.args[0].splitlines()[-1])
            if not i:
                self.assertNotIn("previous_visual", context)
                self.assertNotIn("opening_visual", context)
                continue
            self.assertEqual(context["previous_visual"], scenes[i - 1]["visual"])
            self.assertEqual(context["opening_visual"], scenes[0]["visual"])
        self.assertEqual(api.call_count, 4)

    def test_image_api_orientation_and_cost_selection(self):
        api = self.mock(
            online,
            "openai",
            return_value={"data": [{"b64_json": base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()}]},
        )
        for layout, preset, size in [
            ("wide", "quality", "1536x864"),
            ("short", "balanced", "864x1536"),
        ]:
            story = dict(self.sample, format=layout, scenes=self.sample["scenes"][:1])
            plan.dump(self.root / "plan.json", story)
            self.invoke(
                "illustrate",
                self.root / "plan.json",
                "--assets",
                self.root / layout,
                "--preset",
                "auto",
            )
            endpoint, payload = api.call_args.args
            self.assertEqual(endpoint, "images/generations")
            self.assertEqual(payload["model"], presets.PROFILES[preset].image_model)
            self.assertEqual(payload["size"], size)
            self.assertEqual(payload["quality"], presets.PROFILES[preset].image_quality)
        self.invoke(
            "illustrate", self.root / "plan.json", "--assets", self.root / "custom", "--model", "custom"
        )
        self.assertNotIn("quality", api.call_args.args[1])
        self.assertEqual(api.call_args.args[1]["model"], "custom")

    def test_channel_auto_with_explicit_voice(self):
        profile = self.root / "voice.json"
        plan.dump(profile, dict(engine="openai", speaker="cedar", language="en"))
        with (
            patch.object(channel.cut, "preflight"),
            patch.object(channel.audio, "preflight"),
            patch.object(online, "secret", return_value="test"),
            patch.object(channel.runtime, "generate", return_value=self.sample) as draft,
            patch.object(online, "illustrate") as images,
            patch.object(channel.bundle, "build") as build,
        ):
            self.assertIn("local voice", self.tick("--profile", profile, "--paid-draft")["error"])
            draft.assert_not_called()
            self.assertIn(
                "ready",
                self.tick(
                    "--profile",
                    profile,
                    "--paid-voice",
                    "openai",
                    "--preset",
                    "auto",
                    "--paid-draft",
                    "--paid-images",
                ),
            )
            self.assertEqual(draft.call_args.args[1], "gpt-6.3-astra")
            self.assertEqual(draft.call_args.kwargs["effort"], "high")
            self.assertEqual(images.call_args.args[2], "gpt-image-2.6-sunburst")
            self.assertEqual(images.call_args.kwargs["quality"], "high")
            self.assertEqual(build.call_args.kwargs["cfg"].speaker, "cedar")
            self.assertEqual(plan.load(self.job / "attempt.json")["voice"], "gpt-realtime-2.1-mini")
        self.network.assert_not_called()

    def test_paid_voice_needs_matching_profile_and_build(self):
        with self.assertRaisesRegex(ValueError, "profile"):
            self.tick("--paid-voice", "openai")
        with self.assertRaisesRegex(ValueError, "build"):
            self.invoke("channel", "tick", self.queue, "--upload", "--paid-voice", "openai")
        profile = self.root / "voice.json"
        plan.dump(profile, dict(engine="none"))
        self.assertIn(
            "matching OpenAI",
            self.tick("--paid-draft", "--paid-voice", "openai", "--profile", profile)["error"],
        )
        self.assertFalse((self.job / "attempt.json").exists())
        self.network.assert_not_called()

    def ingest(self, source, slot="001-main", title="My first video"):
        return self.invoke(
            "channel",
            "import",
            self.queue,
            slot,
            source,
            "--title",
            title,
            "--description",
            "Video credits",
            "--tag",
            "example",
        )

    def test_import_never_replaces_or_approves(self):
        source = self.root / "finished.mp4"
        source.write_bytes(b"fixture")
        self.mock(
            import_video,
            "inspect",
            return_value=dict(duration=480.12, decoded=True, width=1920, height=1080),
        )
        result = self.ingest(source)
        self.assertFalse(result["queued"])
        self.assertEqual(Path(result["video"]).read_bytes(), source.read_bytes())
        self.assertIn("waiting for approval", self.tick("--paid-images", "--paid-draft"))
        with self.assertRaisesRegex(ValueError, "in use"):
            self.ingest(source)
        channel_auth.private_save(
            channel_auth.HOME / "youtube.json", dict(channel=dict(id="UC" + "t" * 22, title="Example"))
        )
        args = ["channel", "review", self.queue, "001-main", "--kids", "no", "--synthetic", "no"]
        code = self.invoke(*args)["approval"]
        self.assertTrue(self.invoke(*args, "--approve", code)["queued"])
        Path(result["video"]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "imported MP4 changed"):
            self.invoke(*args)
        self.network.assert_not_called()

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
    def test_import_real_video_and_retry_after_invalid_media(self):
        source = self.root / "clip.mp4"
        source.write_bytes(b"broken")
        with self.assertRaises(RuntimeError):
            self.ingest(source)
        self.assertFalse((self.job / "attempt.json").exists())
        self.assertFalse((self.job / "review").exists())
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "color=navy:s=160x90:r=24:d=1",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=500:duration=1",
                "-c:v",
                "libx264",
                "-c:a",
                "aac",
                str(source),
            ],
            check=True,
        )
        with self.assertRaisesRegex(ValueError, "orientation"):
            self.ingest(source, "001-short-1")
        with self.assertRaisesRegex(ValueError, "whole seconds"):
            self.ingest(source)
        with self.assertRaisesRegex(ValueError, "angle brackets"):
            self.ingest(source, title="<test>")
        self.queue = self.root / "fresh"
        config = calendar_plan.template("A quick example", "UTC", "2031-01-01")
        config["slots"][0]["duration"] = 1
        plan.dump(self.root / "config.json", config)
        self.invoke("channel", "prepare", self.queue, "--from-file", self.root / "config.json")
        data = self.ingest(source)
        self.assertEqual(data["verification"]["duration"], 1)
        self.assertTrue(data["verification"]["decoded"])
        self.assertFalse(data["queued"])
        self.network.assert_not_called()

    def test_offline_planner_embeds_current_presets(self):
        path = self.root / "planner.html"
        self.invoke("channel", "planner", "--out", path)
        html = path.read_text(encoding="utf-8")
        self.assertNotIn("__PRESETS__", html)
        self.assertIn(json.dumps(presets.selections()), html)
        self.assertIn(presets.CHECKED, html)
        self.assertNotIn("OPENAI_API_KEY", html)
