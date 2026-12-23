"""Duration budgets, long writing jobs and frame-accurate local exports. No live services."""
from pathlib import Path
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/brief-to-cut/scripts"))
from studio import audio, bundle, cli, cut, director, editor, media, online, plan, runtime, voice


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.story = plan.load(editor.example('en'))
        self.story.update(format='wide', direction={'pace':'balanced'})

    def invoke(self, *args):
        return cli.run(cli.parser().parse_args(list(map(str, args))))

    def test_parse(self):
        for raw, seconds in [('1h15m',4500), ('1:30:01',5401), ('12:30',750),
                             ('۱۲ دقیقه',720), ('۱۲:۳۰',750), ('۹۰ ثانیه',90), ('01:07',67), ('13h',46800)]:
            self.assertEqual(runtime.parse(raw), seconds)
        for raw in ('-1', '0', '00:60', '9:2', '1:66:15', 'NaN', '1.5', True, None, ''):
            with self.assertRaises(ValueError):
                runtime.parse(raw)
        for raw in ('12:30',0,-2,True,2.5):
            with self.assertRaises(ValueError):
                director.check({'duration':raw})

    def test_long_form_clock(self):
        for duration in (750, 3600, 43200, 46800):
            scenes = [dict(heading=f'Shot {i}', narration=f'This example shot number {i} has a new visual cue.',
                           visual='A changing scene.') for i in range(duration//5)]
            s = dict(self.story, scenes=scenes, direction={'pace':'balanced', 'duration':duration})
            plan.validate(s)
            timeline, _ = media.timing(s, voice.Voice(), None, self.root)
            self.assertEqual(timeline[-1][1],duration)
            self.assertTrue(all(b==c and a<b for (a,b,_),(c,_,_) in zip(timeline,timeline[1:])))
            self.assertEqual(sum(runtime.parts(duration)), duration)
            self.assertLessEqual(max(runtime.parts(duration)),120)
            self.assertEqual(media.captions(s,timeline)[0][-1][1],duration)

    def test_profile_and_draft(self):
        file = self.root/'pick.json'
        plan.dump(file,dict(duration=780,format='vertical',look='print'))
        out = self.root/'out.md'
        self.invoke('draft','Ferries','--direction',file,'--duration','12:30','--out',out)
        self.assertIn('"duration": 750',out.read_text())
        self.assertIn('"format": "vertical"',out.read_text())
        with patch.object(online,'generate') as call, self.assertRaisesRegex(ValueError,'paid writing'):
            self.invoke('draft','Ferries','--direction',file,'--ai','--out',self.root/'bill.json')
        call.assert_not_called()
        with self.assertRaisesRegex(ValueError, '180'):
            self.invoke('draft','Ferries','--duration','181','--format','short','--out',self.root/'a')
        self.assertEqual(cut.dimensions(dict(format='vertical')), (1080,1920))
        runtime.check_format('short',180)

    def test_spoken_budget(self):
        takes = [(2.1,[],None),(2.2,[],None),(2.7,[],None)]
        for target in (8,9,10):
            counts = runtime.allocate(target,[59,61,73],takes)
            self.assertEqual(sum(counts),target*24)
            for frames, (duration, _, _) in zip(counts,takes):
                self.assertGreater(frames, duration*24)
                self.assertLessEqual(frames, math.ceil(duration*24)+24)
        for target in (5,45):
            with self.assertRaisesRegex(ValueError, 'material'):
                runtime.allocate(target,[59,61,73],takes)
        with self.assertRaises(ValueError):
            runtime.allocate(1800,[100,100],[])

    def test_multiple_calls_and_source_order(self):
        sources = ['https://example.org/a','https://example.org/b']
        def part(i):
            scene = self.story['scenes'][i] | {'shot':{'kind':'stock','title':'Rising stocks','source':1}}
            return dict(self.story, scenes=[scene], sources=sources[::1 if i%2==0 else -1])
        out = self.root/'merged.json'
        with patch.object(online,'generate',side_effect=[part(i) for i in range(3)]) as call:
            self.invoke('draft','Ferries '+' '.join(sources),'--duration','5m','--ai','--out',out)
        self.assertEqual(call.call_count,3)
        story = plan.load(out)
        self.assertEqual(story['direction']['duration'],300)
        self.assertEqual(story['sources'],sources)
        self.assertEqual([s['shot']['source'] for s in story['scenes']],[1,2,1])
        with patch.object(online,'generate',return_value=part(1)),self.assertRaisesRegex(ValueError,'URL'):
            runtime.generate('No links supplied','test',dict(duration=300,pace='brisk'),'wide','en')

    def test_upload_limits_are_separate(self):
        plan.dump(self.root/"metadata.json", dict(description="test"))
        plan.dump(self.root/"report.json", dict(duration=43201))
        with self.assertRaisesRegex(ValueError, "12 hours"):
            online.review(self.root, {})
        plan.dump(self.root/"report.json", dict(duration=43200))
        (self.root/"video.mp4").write_bytes(b"fixture")
        self.assertTrue(online.review(self.root, {})[1])

    def test_runtime_warning_and_credits(self):
        r=cut.report([{'kind':'media','video':True},{'kind':'document'},{'kind':'map'}],
                     [(0,4,None),(4,22,None),(22,49,None)],'documentary')
        self.assertEqual(r['video_seconds'],4)
        self.assertEqual(r['longest_without_clip'],[4,49])
        self.assertTrue(any("graphics" in issue for issue in r["review_notes"]))
        self.story['sources']=['https://example.org/'+str(i)+'/'+'a'*300 for i in range(22)]
        folder=self.root/'review'
        bundle.build(self.story,folder)
        self.assertTrue(plan.load(folder/'report.json')['description_overflow'])
        self.assertIn(self.story['sources'][-1],(folder/'description.txt').read_text())
        with self.assertRaisesRegex(ValueError,'5,000'):
            online.review(folder,{})

    @unittest.skipUnless(all(shutil.which(x) for x in ('node','ffmpeg','ffprobe')), 'media tools')
    def test_spoken_join_with_selectable_subtitles(self):
        try:
            cut.preflight()
        except ValueError:
            self.skipTest('npm ci required')
        s=self.story
        s['scenes']=s['scenes'][:3]
        for i, scene in enumerate(s['scenes'],1):
            scene['shot']=dict(kind='media',file=f'{i:02}.jpg')
            shutil.copyfile(editor.DEMO_ART/f'{i:02}.jpg',self.root/f'{i:02}.jpg')
            audio.ff(self.root,'-f','lavfi','-i',f'sine=frequency={250+i*40}:duration=1.6',
                     self.root/f'{i:02}.wav')
        plan.dump(self.root/'plan.json',s)
        dest=self.root/'review'
        with patch.object(cut,'PART_SECONDS',2):
            self.invoke('build',self.root/'plan.json','--duration','6s','--voice','files',
                        '--render','--assets',self.root,'--out',dest)
        report=plan.load(dest/'report.json')
        self.assertEqual(report['error_frames'],0)
        self.assertEqual(report['timeline'],[[0,2],[2,4],[4,6]])
        self.assertEqual(editor.cues(dest/'captions.srt')[-1][1],6)
        probe=subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=duration',
                                       '-of','csv=p=0',str(dest/'video.mp4')],text=True)
        self.assertEqual([float(d) for d in probe.split()],[6,6,6])
