"""Editorial, media selection and offline replay regression tests."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/brief-to-cut/scripts"))
from studio import bundle, cli, cut, editor, editorial, plan, replay, stock


def page(pid=4, title="Oil field"):
    fields = dict(License="cc0", LicenseShortName="CC0", Artist="<b>Example</b>",
                  AttributionRequired="false", ImageDescription="test field")
    return dict(pageid=pid, title="File:"+title, imageinfo=[dict(
        extmetadata={key: {"value": value} for key, value in fields.items()},
        url="https://upload.wikimedia.org/wikipedia/commons/a/a9/Oil.webm",
        descriptionurl="https://commons.wikimedia.org/wiki/File:Oil.webm",
        width=1280, height=720, mime="video/webm", size=5)])


def reply(*pages):
    return json.dumps({"query": {"pages": {str(p["pageid"]): p for p in pages}}}).encode()


class ProductionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.story = plan.load(editor.example("en"))
        self.scene = dict(heading="The first well", narration="Welcome back to our channel.",
                          beat="answer", visual="Oil field with working pumps.",
                          shot=dict(kind="media", query="oil field"))
        self.story.update(format="wide", scenes=[self.scene], direction={"duration": 3})
        self.catalog = self.root/"catalog.json"
        self.row = dict(file="field.mp4", terms="oil field", license="CC0",
                        source="https://example.org/field", credit="Test clip")

    def test_openings_preserve_recordings_and_ties(self):
        self.scene["phrases"] = [self.scene["narration"]]
        text = "Can this oil field supply 2 countries?"
        story, log = editorial.choose(self.story, [text, "Hello everyone!"])
        self.assertEqual(log["selected"], 1)
        self.assertEqual(story["scenes"][0]["narration"], text)
        self.assertNotIn("phrases", story["scenes"][0])
        self.assertEqual(editorial.choose(story, [text])[1]["selected"], 0)
        self.assertIn("phrases", self.scene)
        with self.assertRaisesRegex(ValueError, "recorded narration"):
            bundle.build(self.story, self.root/"x", True, "files", openings=self.catalog)
        with self.assertRaisesRegex(ValueError, "evidence"):
            bundle.build(self.story, self.root/"y", decision={"selected": {}}, openings=self.catalog)

    def test_script_review(self):
        self.story["scenes"].insert(0, dict(self.scene, beat="hook"))
        report = editorial.review(self.story, [(0, 17, None), (17, 20, None)])
        self.assertEqual(report["first_answer_seconds"], 17)
        self.assertTrue(any("advance" in n or "advancing" in n for n in report["notes"]))
        self.assertTrue(any("repeats" in n for n in report["notes"]))
        self.scene["beat"] = "unknown"
        with self.assertRaisesRegex(ValueError, "beat"):
            plan.validate(self.story)

    def test_automatic_camera(self):
        self.scene["shot"] = dict(kind="media", file="01.jpg", framing="detail", pin=[.4, .6])
        shots = cut.resolve(self.story, editor.DEMO_ART)
        updated = editorial.frame_stills(self.story, shots)
        self.assertEqual(updated["scenes"][0]["shot"]["camera"], [.4,.6,1,.4,.6,1.55])
        self.scene["shot"]["camera"] = [.5,.5,1,.5,.5,1.1]
        with self.assertRaisesRegex(ValueError, "framing"):
            cut.resolve(self.story, editor.DEMO_ART)

    def test_reject_unsafe_metadata(self):
        for bad in (dict(mime="text/plain"), dict(size=stock.LIMIT+1), dict(height=300),
                    dict(url="https://upload.wikimedia.org.example.org/wikipedia/commons/a/a9/f.webm"),
                    dict(descriptionurl="http://commons.wikimedia.org/wiki/File:f.webm")):
            item = page()
            item["imageinfo"][0].update(bad)
            self.assertIsNone(stock.candidate(item))
        for key in ["License", "LicenseShortName", "AttributionRequired", "Artist"]:
            item = page()
            item["imageinfo"][0]["extmetadata"][key]["value"] = ""
            self.assertIsNone(stock.candidate(item))
        self.assertEqual(stock.candidate(page())["credit"], "Example / CC0")

    def test_send_only_queries_metadata_by_default(self):
        path, out = self.root/"plan.json", self.root/"results"
        self.story["scenes"].append(dict(self.scene, narration="A second well.",
                                         shot=dict(kind="media", query="private", file="home.mp4")))
        plan.dump(path, self.story)
        args = cli.parser().parse_args(["source", "--plan", str(path), "--out", str(out)])
        with patch.object(stock, "fetch", return_value=reply(page())) as fetch:
            self.assertEqual(cli.run(args)["downloaded"], 0)
            self.assertEqual(fetch.call_count, 1)
            url = fetch.call_args.args[0]
            self.assertIn("oil+field", url)
            self.assertNotIn("private", url)
            self.assertNotIn("Welcome", url)
        self.assertEqual(plan.load(out/"catalog.json"), [])

    def test_download_interleaves_topics_and_checks_body(self):
        out = self.root/"results"
        data = b"\x1aE\xdf\xa3!"
        with patch.object(stock, "fetch", side_effect=[
                reply(page(), page(5)), reply(page(6, "Sea coast")), reply(page(7)),
                b"wrong", data, data]):
            log = stock.source(["oil field", "sea coast"], [7], 2, out)
        self.assertEqual(log["downloaded"], 2)
        self.assertIn("Invalid WebM", log["warnings"][0])
        self.assertFalse((out/"commons-7.webm").exists())
        rows = plan.load(out/"catalog.json")
        self.assertEqual([x["page"] for x in rows], [4, 6])
        self.assertEqual(rows[1]["sha256"], stock.digest(out/rows[1]["file"]))

    def test_reject_weak_match_and_changed_file(self):
        (self.root/"field.mp4").write_bytes(b"test")
        for record, error in [(dict(terms="field mice"), "No close match"),
                              (dict(sha256="wrong"), "Media changed"),
                              (dict(source="file:///tmp/test"), "HTTPS"),
                              (dict(file="../field.mp4"), "filenames")]:
            plan.dump(self.catalog, [dict(self.row, **record)])
            with self.assertRaisesRegex(ValueError, error):
                stock.prepare(self.story, self.root, self.catalog)

    def test_duplicate_clip_ranges(self):
        self.story["scenes"].append(dict(self.scene, narration="A new view."))
        row = dict(self.row, sha256="test")
        with patch.object(editorial, "check_frames", return_value={"flags": []}):
            story, log = stock.assign(self.story, {0: [row], 1: [row, dict(row, start=3)]},
                                      self.root, [(0,3,None), (3,6,None)])
        self.assertEqual(log[1]["rejected"][0]["reason"], "Repeated footage")
        self.assertEqual(story["scenes"][1]["shot"]["start"], 3)
        self.assertEqual(story["sources"].count(row["source"]), 1)

    def test_reserve_explicit_footage(self):
        path = self.root / "private.mov"
        path.write_bytes(b"fixture")
        self.story["scenes"].append(dict(self.scene, narration="A fixed view.",
                                         shot=dict(kind="media", file=path.name)))
        row = dict(self.row, sha256=stock.digest(path))
        with patch.object(editorial, "check_frames", return_value={"flags": []}):
            story, log = stock.assign(self.story, {0: [row, dict(row, start=4)]},
                                      self.root, [(0,3,None), (3,6,None)])
        self.assertEqual(story["scenes"][0]["shot"]["start"], 4)
        self.assertEqual(log[0]["rejected"][0]["reason"], "Repeated footage")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_clip_fallback_and_replay(self):
        try:
            cut.preflight()
        except ValueError as exc:
            self.skipTest(str(exc))
        rows = []
        for name, source in [("short", "testsrc2=d=1"), ("dark", "color=c=black:d=4"),
                             ("still", "color=c=blue:d=4"), ("field", "testsrc2=d=4")]:
            rows.append(dict(self.row, file=name+".mp4"))
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source+":r=24:s=160x90",
                            "-c:v", "libx264", str(self.root/rows[-1]["file"])], check=True)
        plan.dump(self.catalog, rows)
        out = self.root/"review"
        bundle.build(self.story, out, True, assets=self.root, catalog=self.catalog, freeze=True)
        log = plan.load(out/"footage.json")[0]
        self.assertEqual(log["chosen"]["file"], "field.mp4")
        self.assertEqual(len(log["rejected"]), 3)
        report = plan.load(out/"report.json")
        self.assertEqual(report["error_frames"], 0)
        html = (out/"index.html").read_text()
        self.assertIn('href="footage.json"', html)
        self.assertIn("First answer", html)
        self.assertIn("One shot type", html)
        self.assertEqual(report["frame_review"]["samples"], 9)
        with patch.object(stock, "fetch", side_effect=AssertionError), \
                patch("studio.voice.synthesize", side_effect=AssertionError):
            result = replay.run(out/"replay", self.root/"rebuild")
        self.assertTrue(result["byte_identical"])
        (out/"replay"/"picture-0001.mp4").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "changed"):
            replay.run(out/"replay", self.root/"tampered")
        self.assertFalse((self.root/"tampered").exists())


if __name__ == "__main__":
    unittest.main()
