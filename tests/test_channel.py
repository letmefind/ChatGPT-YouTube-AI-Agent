"""No Google login, external requests or paid rendering in these tests."""

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/brief-to-cut/scripts"))
from studio import calendar_plan as cal
from studio import channel, cli, editor, online, plan
from studio import channel_auth as auth

UTC = timezone.utc
CHANNEL = {"id": "UC" + "x" * 22, "title": "Test destination"}


class ChannelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "queue"
        self.path = self.root / "001-main"
        self.cut = self.path / "review"
        self.clock = self.patch(channel, "now", return_value=datetime(2099, 1, 1, 12, tzinfo=UTC))
        self.patch(auth, "HOME", Path(tmp.name) / "private")
        self.network = self.patch(online, "call", side_effect=AssertionError("unexpected network"))
        self.config = cal.template("How do ships float?", "UTC", "2099-01-01")
        self.root.mkdir()
        self.write()
        self.invoke("prepare")
        auth.private_save(auth.HOME / "youtube.json", dict(channel=CHANNEL))

    def patch(self, obj, name, *args, **kw):
        p = patch.object(obj, name, *args, **kw)
        self.addCleanup(p.stop)
        return p.start()

    def invoke(self, action, *args):
        return cli.run(cli.parser().parse_args(["channel", action, str(self.root), *map(str, args)]))

    def write(self):
        plan.dump(self.root / "schedule.json", self.config)

    def fake_cut(self):
        self.cut.mkdir()
        story = plan.load(editor.example("en"))
        story["format"] = "wide"
        plan.dump(self.cut / "plan.json", story)
        plan.dump(self.cut / "metadata.json", {k: story[k] for k in ("title", "tags", "description")})
        plan.dump(self.cut / "report.json", dict(verification=dict(duration=480, decoded=True)))
        (self.cut / "video.mp4").write_bytes(b"fixture")

    def request(self, *extra):
        return self.invoke("review", "001-main", "--kids", "no", "--synthetic", "yes", *extra)

    def approve(self):
        preview = self.request()
        self.assertFalse(preview["queued"])
        self.assertTrue(self.request("--approve", preview["approval"])["queued"])

    def due(self, hour=16):
        self.clock.return_value = datetime(2099, 1, 1, hour, tzinfo=UTC)
        return self.invoke("tick", "--upload")["001-main"]

    def test_private_rehearsal_at_midnight(self):
        root = self.root / "practice"
        self.clock.return_value = datetime(2099, 1, 1, 23, 59, tzinfo=UTC)
        args = cli.parser().parse_args(["channel", "demo", "--out", str(root)])
        self.assertTrue(cli.run(args)["private"])
        (job,) = cal.read(root)
        self.assertEqual(job["upload"], "2099-01-02T00:00+00:00")
        self.assertIsNone(job["publish"])
        self.assertEqual(len(list((root / "001-short-1/assets").glob("*.jpg"))), 5)
        with self.assertRaises(FileExistsError):
            cli.run(args)
        self.network.assert_not_called()

    def test_change_during_upload_setup(self):
        self.fake_cut()
        self.approve()

        def replace(*args):
            (self.cut / "video.mp4").write_bytes(b"changed")
            return {}, "https://www.googleapis.com/upload/test"

        self.network.side_effect = replace
        with patch.object(auth, "access", return_value="dummy"):
            self.assertIn("changed", self.due()["error"])
            self.assertEqual(self.network.call_count, 1)
            self.assertIn("locked", self.due())

    def test_calendar_slots_private_and_overrides(self):
        self.config["ideas"].append("Why are ships hollow?")
        self.config["slots"][1].update(every_days=5, publish=None)
        self.write()
        rows = self.invoke("plan")
        self.assertEqual(len(rows), 8)
        self.assertEqual([j["duration"] for j in rows[:4]], [480, 35, 40, 45])
        self.assertEqual(rows[4]["build"], "2099-01-04T08:00+00:00")
        self.assertEqual(rows[5]["upload"], "2099-01-06T17:00+00:00")
        self.assertIsNone(rows[5]["publish"])
        self.assertEqual(self.invoke("prepare")["prepared"], 8)
        self.assertIn("480 seconds", (self.path / "prompt.md").read_text())
        self.assertIn("misconception", (self.root / "002-short-2/prompt.md").read_text())
        self.assertEqual(self.invoke("status")["002-main"], "planned")

    def test_time_change_preserves_wall_time(self):
        self.config.update(timezone="Europe/Stockholm", start="2027-03-26", ideas=["A", "B"])
        a, *_, b, c, d, e = cal.jobs(self.config)
        self.assertEqual(a["publish"], "2027-03-26T19:00+01:00")
        self.assertEqual(b["publish"], "2027-03-29T19:00+02:00")
        for day in ("2027-03-28", "2027-10-31"):
            self.config["start"] = day
            self.config["slots"][0]["build"] = "0 02:30"
            with self.assertRaisesRegex(ValueError, "skipped or ambiguous"):
                cal.jobs(self.config)

    def test_invalid_calendar(self):
        for update in (
            dict(ideas=["a", "A"]),
            dict(ideas=[]),
            dict(every_days=0),
            dict(language="xx"),
            dict(slots=[cal.SLOTS[0]] * 2),
            dict(timezone="Mars/Moon"),
        ):
            with self.subTest(update=update), self.assertRaises(ValueError):
                cal.jobs(dict(self.config, **update))
        for change in (
            dict(id="../evil"),
            dict(upload="0 07:00"),
            dict(build="0 26:00"),
            dict(publish="0 16:00"),
            dict(duration=181, format="short"),
            dict(every_days=False),
        ):
            with self.assertRaises(ValueError):
                cal.jobs(dict(self.config, slots=[dict(cal.SLOTS[0], **change)]))

    def test_duplicate_run_and_paid_opt_in(self):
        self.assertIn("waiting for plan", self.invoke("tick", "--build")["001-main"])
        self.assertFalse((self.path / "attempt.json").exists())
        with self.assertRaises(ValueError):
            self.invoke("tick", "--paid-images", "--upload")
        with (
            patch.object(channel.cut, "preflight"),
            patch.object(channel.audio, "preflight"),
            patch.object(online, "secret", return_value="fake"),
            patch.object(
                channel.runtime, "generate", side_effect=ValueError("test failure")
            ) as generate,
        ):
            args = ["--job", "001-main", "--build", "--paid-draft"]
            self.assertIn("error", self.invoke("tick", *args)["001-main"])
            self.assertIn("paused", self.invoke("tick", *args)["001-main"])
            generate.assert_called_once()

    def test_prepared_identity_and_local_voice(self):
        self.config["ideas"][0] = "Changed"
        self.write()
        self.assertIn("error", self.invoke("tick", "--build")["001-main"])
        with self.assertRaisesRegex(ValueError, "changed"):
            self.invoke("prepare")
        self.config["ideas"][0] = "How do ships float?"
        self.write()
        profile = self.root / "voice.json"
        plan.dump(profile, dict(engine="openai"))
        self.assertIn(
            "local voice",
            self.invoke("tick", "--job", "001-main", "--paid-draft", "--build", "--profile", profile)[
                "001-main"
            ]["error"],
        )

    def test_no_upload_without_explicit_approval(self):
        self.fake_cut()
        self.assertIn("waiting for approval", self.due())
        self.assertIn("waiting for approval", self.invoke("status")["001-main"])
        with self.assertRaises(ValueError):
            self.request("--approve", "anything")
        self.approve()
        self.invoke("cancel", "001-main")
        self.assertIn("waiting for approval", self.due())
        self.network.assert_not_called()

    def test_scheduled_send_and_no_repeat(self):
        self.fake_cut()
        self.approve()
        self.assertEqual(self.due(15), "queued")
        self.assertFalse((self.cut / "upload.lock").exists())
        self.network.side_effect = [
            ({}, "https://www.googleapis.com/upload/test"),
            (
                dict(id="xyz", status=dict(privacyStatus="private", publishAt="2099-01-01T19:00:00Z")),
                None,
            ),
        ]
        with patch.object(auth, "access", return_value="dummy") as access:
            response = self.due()
            access.assert_called_once_with(CHANNEL["id"])
        self.assertFalse(response["check_studio"])
        self.assertIn("sent", self.due())
        self.assertEqual(self.network.call_count, 2)
        self.assertEqual(
            self.network.call_args_list[0].args[2]["status"],
            dict(
                privacyStatus="private",
                publishAt="2099-01-01T19:00:00Z",
                selfDeclaredMadeForKids=False,
                containsSyntheticMedia=True,
            ),
        )
        self.assertTrue((self.path / "receipt.json").exists())
        self.assertNotIn("dummy", (self.path / "receipt.json").read_text())

    def test_private_only_and_uncertain_upload(self):
        self.config["slots"][0]["publish"] = None
        self.write()
        self.fake_cut()
        self.assertNotIn("publishAt", self.request()["preview"]["submission"]["status"])
        self.approve()
        self.network.side_effect = RuntimeError("test timeout")
        with patch.object(auth, "access", return_value="dummy"):
            self.assertIn("error", self.due(20))
            self.assertIn("locked", self.due(21))
            self.network.assert_called_once()

    def test_edited_video_metadata_and_timing(self):
        self.fake_cut()
        self.approve()
        (self.cut / "video.mp4").write_bytes(b"other")
        self.assertIn("stale", self.due()["error"])
        self.approve()
        p = self.cut / "metadata.json"
        plan.dump(p, dict(plan.load(p), title="Revised title"))
        self.assertIn("stale", self.due()["error"])
        self.approve()
        self.config["slots"][0]["publish"] = "0 20:00"
        self.write()
        self.assertIn("stale", self.due()["error"])
        self.approve()
        self.assertEqual(self.due(20), "publication time passed")
        self.network.assert_not_called()

    def test_account_changed_and_cancellation_during_auth(self):
        self.fake_cut()
        self.approve()
        auth.private_save(auth.HOME / "youtube.json", dict(channel=dict(CHANNEL, id="UC" + "z" * 22)))
        self.assertIn("channel changed", self.due()["error"])
        with patch.object(auth, "access", side_effect=lambda _id: self.invoke("cancel", "001-main")):
            self.assertIn("cancelled", self.due()["error"])
        self.network.assert_not_called()

    def test_reject_stale_publication_before_upload(self):
        for privacy, t in [("public", "2099-01-10T12:00:00Z"), ("private", "2001-01-01T01:00:00Z")]:
            with self.assertRaises(ValueError):
                online.check_publish(dict(privacyStatus=privacy, publishAt=t))

    def test_pause_on_schedule_edit(self):
        def edit(*args):
            self.config["every_days"] = 4
            self.write()

        with patch.object(channel.time, "sleep", side_effect=edit), patch("builtins.print"):
            with self.assertRaisesRegex(ValueError, "Schedule changed"):
                self.invoke("watch", "--build", "--seconds", "10")

    def test_build_watcher_exits_on_completed_jobs(self):
        self.fake_cut()
        with patch("builtins.print"):
            r = self.invoke("watch", "--build", "--job", "001-main")
        self.assertTrue(r["completed"])

    def test_paid_draft_waits_for_local_media_without_rebilling(self):
        story = plan.load(editor.example("en"))
        story["format"] = "wide"
        with (
            patch.object(channel.cut, "preflight"),
            patch.object(channel.audio, "preflight"),
            patch.object(online, "secret", return_value="test"),
            patch.object(channel.runtime, "generate", return_value=story) as generate,
            patch.object(channel.bundle, "build") as build,
        ):
            for _ in range(2):
                result = self.invoke("tick", "--build", "--job", "001-main", "--paid-draft")
                self.assertIn("waiting for media", result["001-main"])
            self.assertFalse((self.path / "attempt.json").exists())
            (self.path / "assets/01.jpg").touch()
            self.invoke("tick", "--build", "--job", "001-main")
            generate.assert_called_once()
            build.assert_called_once()

    def test_paid_draft_images_and_render_are_separate(self):
        job = self.invoke("plan")[0]
        story = plan.load(editor.example("en"))
        story["format"] = "wide"
        with (
            patch.object(channel.cut, "preflight"),
            patch.object(channel.audio, "preflight"),
            patch.object(online, "secret", return_value="test"),
            patch.object(channel.runtime, "generate", return_value=story),
            patch.object(online, "illustrate") as illustrate,
            patch.object(channel.bundle, "build") as build,
        ):
            res = self.invoke("tick", "--build", "--job", job["id"], "--paid-draft", "--paid-images")
            self.assertIn("ready", res[job["id"]])
            self.assertEqual(build.call_args.args[0]["direction"]["duration"], 480)
            illustrate.assert_called_once()
            self.assertTrue((self.path / "plan.json").is_file())
            self.network.assert_not_called()

    def test_channel_private_only_rejects_replaced_media(self):
        self.fake_cut()
        self.approve()
        report = self.cut / "report.json"
        plan.dump(report, dict(verification=dict(duration=477, decoded=True)))
        self.assertIn("verification", self.due()["error"])
        self.network.assert_not_called()

    def test_oauth_destination_must_be_unique(self):
        self.network.side_effect = [
            ({"items": []}, None),
            ({"items": [dict(id=CHANNEL["id"], snippet={"title": "Test destination"})]}, None),
        ]
        with self.assertRaises(ValueError):
            auth.identify("dummy")
        self.assertEqual(auth.identify("dummy"), CHANNEL)

    @unittest.skipUnless(find_spec("google_auth_oauthlib"), "optional Google authorization library")
    def test_google_consent_refresh_and_disconnect(self):
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow

        client = self.root / "client.json"
        plan.dump(
            client,
            {
                "installed": dict(
                    client_id="sample",
                    client_secret="fixture",
                    auth_uri="https://accounts.google.com/o/oauth2/auth",
                    token_uri=auth.GOOGLE,
                )
            },
        )
        (auth.HOME / "youtube.json").unlink()
        response = Mock(token="short", refresh_token="refresh")
        with (
            patch.object(InstalledAppFlow, "run_local_server", return_value=response),
            patch.object(auth, "identify", return_value=CHANNEL),
        ):
            self.assertEqual(auth.connect(client), CHANNEL)
            self.assertNotIn("short", json.dumps(auth.saved()))

            def refresh(creds, request):
                creds.token = "access"

            with patch.object(Credentials, "refresh", new=refresh):
                self.assertEqual(auth.access(CHANNEL["id"]), "access")
                with patch.object(auth, "identify", return_value=dict(id="unknown")):
                    with self.assertRaisesRegex(ValueError, "different channel"):
                        auth.access(CHANNEL["id"])
        cli.run(cli.parser().parse_args(["channel", "disconnect"]))
        self.assertFalse((auth.HOME / "youtube.json").exists())
