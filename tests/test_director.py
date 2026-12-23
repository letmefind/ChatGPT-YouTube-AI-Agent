"""Exercise both direction modes, media contracts and real silent H.264 export."""
import json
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
from studio import cli, cut, director, editor, online, plan, bundle
from tools.package import package


class DirectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.story = plan.load(editor.example("en"))
        self.story["scenes"] = self.story["scenes"][:2]
        self.story["sources"] = ["https://example.org/verified"]
        self.story["direction"] = {"look": "print", "pace": "brisk"}
        self.chart = dict(kind="chart", title="Rain", label="Observed", detail="Annual mm",
                          points=[["May", 30], ["June", 20]], range=[0, 40], source=1)

    def invoke(self, *args):
        return cli.run(cli.parser().parse_args(list(map(str, args))))

    def test_auto_and_ask(self):
        path = self.root / "idea.md"
        with patch("builtins.input", side_effect=AssertionError):
            self.invoke("draft","oil forecast","--mode","auto","--out",path)
        self.assertIn('"content": "documentary"',path.read_text())
        ask = self.root / "user.md"
        with patch("builtins.input",side_effect=["tutorial","", "print","restrained",""]) as question:
            self.invoke("draft","oil forecast","--mode","ask","--pace","brisk","--out",ask)
        self.assertEqual(question.call_count,5)
        for word in ("step-by-step", "print", "restrained", "brisk"):
            self.assertIn(word,ask.read_text())

    def test_profile_and_precedence(self):
        path = self.root / "profile.json"
        plan.dump(path, {"look":"print", "animation":"kinetic"})
        story = self.root / "story.json"
        plan.dump(story, self.story)
        self.invoke("build",story,"--direction",path,"--look","electric","--out",self.root/"review")
        saved = plan.load(self.root/"review/direction.json")
        self.assertEqual((saved["look"],saved["animation"],saved["pace"]),("electric","kinetic","brisk"))
        with self.assertRaises(ValueError):
            director.check({"voice":"openai"})
        with self.assertRaises(ValueError):
            director.check({"animation":"unverified"})

    def test_picker_packaged(self):
        path = self.root/"director.html"
        self.invoke("direct","--out",path)
        page = path.read_text()
        self.assertNotIn("__OPTIONS__",page)
        self.assertIn("direction.json",page)
        with self.assertRaises(FileExistsError):
            self.invoke("direct","--out",path)
        package(self.root/"plugin.zip")
        with ZipFile(self.root/"plugin.zip") as z:
            for name in ("cut.py","score.py","direction.html","cut.cjs","direction.md"):
                self.assertTrue(any(f.endswith("/"+name) for f in z.namelist()))

    def test_api_shots(self):
        raw = dict(kind="chart", low=0, high=40, title="Rain",label="Observed",detail="Annual mm",
                   source=1, series=[dict(label=k,value=v) for k,v in self.chart["points"]])
        self.story["scenes"][0]["shot"] = raw
        converted = plan.convert_api(self.story)
        self.assertEqual(converted["scenes"][0]["shot"], self.chart)
        with self.assertRaises(ValueError):
            cut.validate(dict(self.chart,source=2),self.story["sources"])
        for bad in (dict(points=[["X",100],["Y",1]]),dict(range=[50,0]),dict(source=False)):
            with self.assertRaises(ValueError):
                cut.validate(self.chart|bad,self.story["sources"])

    def test_reject_unsafe_media_and_coordinates(self):
        for shot in (dict(kind="media",file="../outside.jpg"),dict(kind="media",file="https://invalid"),
                     dict(kind="document",source=1,highlight=[.5,.4,.7,.1]),
                     dict(kind="map",source=1,bounds=[0,0,1,1],route=[[0,0],[10,1]]),
                     dict(kind="media",camera=[0,0,1,0,0,0]),dict(kind="media",zoom=float("nan"))):
            with self.assertRaises(ValueError):
                cut.validate(shot,self.story["sources"])
        with self.assertRaisesRegex(ValueError,"shot 1"):
            cut.resolve(self.story,self.root)
        for s in self.story["scenes"]:
            s["shot"] = {"kind":"type","title":"Only words"}
        with self.assertRaisesRegex(ValueError,"visual evidence"):
            cut.resolve(self.story,None)

    def test_previews_never_upload(self):
        plan.dump(self.root/"report.json",{"visuals":"layout preview only"})
        with patch.object(online,"call",side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError,"missing media"):
                online.upload(self.root,{},None)

    @unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg") and shutil.which("ffprobe")
                         and (cut.HERE.parent/"node_modules/@napi-rs/canvas").exists(),"Motion tools missing")
    def test_render_directed_vertical_with_local_clip(self):
        self.story["scenes"][0]["shot"] = self.chart
        self.story["scenes"][1]["shot"] = dict(kind="media",start=.1,credit="Generated test pattern")
        for i,s in enumerate(self.story["scenes"]):
            s["narration"] = ["Watch the rain.","See the results."][i]
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=240x240:d=4",
                        "-c:v","libx264",str(self.root/"02.mp4")],check=True)
        dest=self.root/"cut"
        bundle.build(self.story,dest,True,assets=self.root)
        report=plan.load(dest/"report.json")
        self.assertEqual(report["shot_types"],["chart","video"])
        self.assertEqual(report["verification"]["width"],1080)
        self.assertTrue(report["verification"]["decoded"])
        self.assertNotIn(str(self.root), (dest/"plan.json").read_text())
        self.assertEqual(plan.load(dest/"direction.json")["captions"],"burn")
