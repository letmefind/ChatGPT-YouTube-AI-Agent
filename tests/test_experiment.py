"""Offline behavior checks for evidence selection and the isolated solver."""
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
SKILL = ROOT / "skills/brief-to-cut"
sys.path.insert(0, str(SKILL / "scripts"))
sys.path.insert(0, str(ROOT))
from studio import cli, editor, experiment, media, online, plan, reference
from tools.package import package


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.brief = plan.load(editor.REF / "reference.json")
        self.path = self.folder / "brief.json"

    def review(self):
        plan.dump(self.path, self.brief)
        return cli.run(cli.parser().parse_args(["pitch", str(self.path)]))

    def test_selects_observable_experiment(self):
        result = self.review()
        self.assertEqual(result["selected"]["id"], "tile-recovery")
        self.assertFalse(result["decisions"][0]["eligible"])
        self.assertGreaterEqual(len(result["decisions"][0]["reasons"]), 2)

    def test_mismatch_beats_feasibility_in_either_order(self):
        bad, good = self.brief["candidates"]
        bad.update(proof="recorded", viewer_can_check=True, depends_on_test=True)
        for items in ([good,bad], [bad,good], [bad]):
            self.brief["candidates"] = items
            selected = self.review()["selected"]
            self.assertEqual(selected, good if good in items else None)

    def test_model_is_not_interchangeable(self):
        self.brief["reference"]["model_required"] = "ChatGPT"
        self.assertIsNone(self.review()["selected"])
        with self.assertRaisesRegex(ValueError, "Substitutes"):
            reference.select(self.path)

    def test_rejects_copied_title_and_unseen_clip(self):
        self.brief["candidates"][1]["title"] = self.brief["reference"]["title"].lower()
        self.assertIsNone(self.review()["selected"])
        self.brief["reference"]["observations"] = []
        with self.assertRaisesRegex(ValueError, "visible"):
            self.review()

    def test_bare_link_never_sent_to_paid_generation(self):
        with patch.object(online, "call", side_effect=AssertionError):
            for command in ["produce", "draft"]:
                args = [command, "Try https://youtu.be/example", "--out", str(self.folder / "out")]
                with self.assertRaisesRegex(ValueError, "Inspect"):
                    cli.run(cli.parser().parse_args(args))

    def test_experiment_title_cannot_claim_a_different_test(self):
        idea = self.brief["candidates"][1]
        idea["title"] = "Could AI work out what a pear costs?"
        self.assertIsNone(self.review()["selected"])
        idea["title"] = reference.tile_title(28, True)
        idea["run"]["grid"] = 16
        self.assertIsNone(self.review()["selected"])

    def test_reference_cannot_silently_change_input(self):
        self.review()
        for extra in (["--seed", "100"], ["--grid", "8"],
                      ["--photo", str(editor.DEMO_ART / "01.jpg"), "--credit", "Author"]):
            args = ["experiment", "--reference", str(self.path), "--out", str(self.folder / "result")]
            with self.assertRaisesRegex(ValueError, "grid, seed or source photo"):
                cli.run(cli.parser().parse_args(args + extra))

    def test_recorded_pitches_need_ordered_scenes(self):
        picked = self.brief["candidates"][1]
        picked.update(proof="recorded")
        for steps in (None, [1, 2, 1], [True, 2, 3], [3, 5, 4], [2, 3, 41]):
            picked["proof_scenes"] = steps
            self.assertIsNone(self.review()["selected"])

    def test_requires_distinct_assets(self):
        story = plan.load(editor.example("en"))
        picked = self.brief["candidates"][1]
        picked.update(title=story["title"], proof="recorded", proof_scenes=[1, 3, 5])
        decision = self.review()
        with self.assertRaisesRegex(ValueError, "approved still"):
            reference.check_recording(decision, story, self.folder)
        for n in range(1,6):
            shutil.copyfile(editor.DEMO_ART / "01.jpg", self.folder / f"{n:02}.jpg")
        with self.assertRaisesRegex(ValueError, "distinct"):
            reference.check_recording(decision, story, self.folder)
        for n in [3,5]:
            name = f"{n:02}.jpg"
            shutil.copyfile(editor.DEMO_ART / name, self.folder / name)
        reference.check_recording(decision, story, self.folder)
        self.assertEqual(len(decision["proof_sha256"]), 3)
        extra = self.folder / "01.png"
        shutil.copyfile(self.folder / "01.jpg", extra)
        with self.assertRaisesRegex(ValueError, "exactly one"):
            reference.check_recording(decision, story, self.folder)
        extra.unlink()
        story["title"] = "A different promise"
        with self.assertRaisesRegex(ValueError, "title"):
            reference.check_recording(decision, story, self.folder)

    def test_measurement_requires_complete_key_and_agreement(self):
        trial = dict(side=2, key=[3,0,1,2], order=[1,2,3,0], wrong=[])
        self.assertEqual(experiment.evaluate(trial), 4)
        trial["order"] = [2,1,3,0]
        with self.assertRaisesRegex(ValueError, "positions"):
            experiment.evaluate(trial)
        trial["order"] = [2,2,3,0]
        with self.assertRaisesRegex(ValueError, "permutation"):
            experiment.evaluate(trial)

    def test_script_depends_on_actual_inference_and_error_count(self):
        for order,wrong in [([0,1,2,3],[]), ([1,0,2,3],[0,1]), ([3,0,1,2],[0,1,2,3])]:
            trial = dict(side=2,key=[0,1,2,3],order=order, wrong=wrong, seed=7, sample=False,
                         guesses={"scrambled":["quilt"],"recovered":["panda"]})
            data = experiment.story(trial, "My picture", None)
            text = " ".join(s["narration"] for s in data["scenes"]).lower()
            self.assertIn("quilt", text)
            self.assertIn("panda", text)
            self.assertNotIn("fox", text)
            self.assertEqual("perfect match" in text, not wrong)
            self.assertEqual("swap those two" in text, len(wrong)==2)

    @unittest.skipUnless(shutil.which("node"), "Node.js not installed")
    def test_blind_solver_has_only_edges_and_handles_uninformative_tiles(self):
        library = SKILL / "scripts/studio/jigsaw.cjs"
        code = """
const {solve, shuffle}=require(process.argv[1]);
const borders=[[1,10,2,20],[10,3,4,30],[5,40,20,6],[40,7,30,8]];
const a=[2,0,3,1];
const solved=solve(a.map(i=>borders[i].map(x=>[x])));
const blank=solve(a.map(()=>[[0],[0],[0],[0]]));
console.log(JSON.stringify([solved.order.map(id=>a[id]),blank.order,shuffle(32,42),shuffle(32,50)]));
"""
        solved, blank, one, two = json.loads(subprocess.check_output(["node","-e",code,str(library)]))
        self.assertEqual(solved,[0,1,2,3])
        self.assertEqual(sorted(blank),[0,1,2,3])
        self.assertNotEqual(one,two)

    def test_packaged_reference_and_dependencies(self):
        plugin = self.folder / "dist.zip"
        package(plugin)
        with ZipFile(plugin) as z:
            z.extractall(self.folder)
            self.assertFalse(any("node_modules" in f for f in z.namelist()))
        skill = self.folder / "skills/brief-to-cut"
        for path in ["scripts/studio/motion.cjs","scripts/studio/prepare.cjs",
                     "scripts/studio/jigsaw.cjs","scripts/package-lock.json","references/experiments.md"]:
            self.assertTrue((skill / path).exists())
        out = subprocess.check_output([sys.executable, str(skill / "scripts/agent.py"),
                                       "pitch", str(skill / "references/reference.json")])
        self.assertEqual(json.loads(out)["selected"]["id"],"tile-recovery")

    def test_captions_preserve_spoken_clauses(self):
        for left, right in [("Can you spot the animal in these squares", "before the AI does?"),
                            ("Now watch what happens", "as those little matches start to connect.")]:
            words = (left + " " + right).split()
            parts = [" ".join(words[a:b]) for a,b in media.phrases(words, "en")]
            self.assertEqual(parts, [left, right])

    def test_drift_and_caption_failures_stop_delivery(self):
        mock = json.dumps({"streams":[
            dict(codec_type="video",width=1080,height=1920,codec_name="h264",duration=3.0),
            dict(codec_type="audio",codec_name="aac",duration=3.0)]})
        with patch("studio.audio.execute") as run:
            run.return_value.stdout = mock
            for d,cues in [(3.2,[(0,3.2,"A")]),(3,[(0,2,"A"),(1,3,"B")]),(3,[(0,2,"A")])]:
                with self.assertRaises(ValueError):
                    media.verify(self.folder / "test.mp4",d,cues,(1080,1920))
