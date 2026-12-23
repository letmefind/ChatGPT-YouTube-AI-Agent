"""One reproducible episode. Only setup() downloads data. No external inference."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

from . import audio, bundle, models, plan, reference, voice

HERE = Path(__file__).resolve().parent
BASE = "https://media.githubusercontent.com/media/onnx/models/main/validated/vision/classification/"
SOURCE = "https://commons.wikimedia.org/wiki/File:Red_Fox_(52098529311).jpg"
MODEL = "https://github.com/onnx/models/tree/main/validated/vision/classification/mobilenet"
RESOURCES = {
    "mobilenet.onnx": (BASE + "mobilenet/model/mobilenetv2-12.onnx",
                       "c0c3f76d93fa3fd6580652a45618618a220fced18babf65774ed169de0432ad5"),
    "imagenet.txt": ("https://raw.githubusercontent.com/pytorch/hub/master/imagenet_classes.txt",
                     "1f386e0d1cb6e28b9c2dac651c3dea6801e98ad1b41a14ce6bb1a093d72069f5"),
    "fox.jpg": ("https://upload.wikimedia.org/wikipedia/commons/b/bf/Red_Fox_(52098529311).jpg",
                "a6d89097d85da37c8906755addfae04f6e635605eca7432fb760d4c6cfd76f61")
}


def directory():
    return Path(os.getenv("BTC_VISION_DIR", "models/vision")).expanduser().resolve()


def setup():
    root = directory()
    root.mkdir(exist_ok=True, parents=True)
    for name, (url, digest) in RESOURCES.items():
        dest = root / name
        if not dest.exists():
            with TemporaryDirectory(dir=root) as tmp:
                target = Path(tmp) / name
                try:
                    req = Request(url, headers={
                        "User-Agent": "BriefToCut/0.4 (+https://github.com/letmefind/ChatGPT-YouTube-AI-Agent)"
                    })
                    with urlopen(req, timeout=90) as response:
                        target.write_bytes(response.read(18_000_000))
                except OSError:
                    raise RuntimeError(f"Could not retrieve {name}. See the experiment guide.") from None
                models.verify(target, digest)
                os.link(target, dest)
        models.verify(dest, digest)
    return dict(directory=str(root), verified=list(RESOURCES))


def classify(root, work):
    try:
        import numpy as np
        import onnxruntime as rt
    except ImportError:
        raise ValueError("Install numpy and onnxruntime for local classification.") from None
    rt.disable_telemetry_events()
    options = rt.SessionOptions()
    options.intra_op_num_threads = 2
    session = rt.InferenceSession(str(root / "mobilenet.onnx"), sess_options=options,
                                  providers=["CPUExecutionProvider"])
    labels = (root / "imagenet.txt").read_text(encoding="utf-8").splitlines()
    result = {}
    for variant in ("scrambled", "recovered", "original"):
        # The renderer supplies RGBA tensors. Apply the model's ImageNet normalization.
        pixels = np.fromfile(work / (variant + ".rgba"), dtype="uint8").reshape(224, 224, 4)
        channels = (pixels[:, :, :3] / 255 - [.485, .456, .406]) / [.229, .224, .225]
        batch = channels.transpose(2, 0, 1).astype("float32")[None]
        logits = session.run(None, {session.get_inputs()[0].name: batch})[0][0]
        if len(logits) != 1000 or not np.isfinite(logits).all():
            raise ValueError("Invalid MobileNet output")
        result[variant] = [labels[i] for i in np.argsort(logits)[::-1][:3]]
    return result


def evaluate(trial):
    count = trial["side"] ** 2
    if any(sorted(trial[k]) != list(range(count)) for k in ("key", "order")):
        raise ValueError("The tile list is not a permutation")
    wrong = [j for j, i in enumerate(trial["order"]) if trial["key"][i] != j]
    if wrong != trial["wrong"]:
        raise ValueError("Tile positions did not verify")
    return count - len(wrong)


def story(trial, credit, url):
    size = trial["side"] ** 2
    first, second = [trial["guesses"][k][0] for k in ("scrambled", "recovered")]
    errors = size - evaluate(trial)
    noun = "animal" if trial["sample"] else "subject"
    steps = [
        ("Your turn", f"Can you spot the {noun} in these squares before the AI does?",
         "Start on the real shuffled input. Hold the guess until after the countdown."),
        ("First prediction", f"Its first guess? {first.capitalize()}.",
         "Show MobileNet's top label for the scrambled input."),
        ("The challenge", f"That's one photo, cut into {size:,} pieces. I shuffled them all, but kept them upright.",
         "Separate the pieces in depth. Keep the original hidden."),
        ("One seam", "A separate program gets just the edges. Watch these two pieces snap together.",
         "Enlarge a pair selected from the recorded joins. Highlight the shared seam."),
        ("The rebuild", "Now watch what happens as those little matches start to connect.",
         "Illustrate the join sequence, then show the actual recovered grid."),
        ("Second prediction", f"Same AI. Same pieces. This time, it says {second}.",
         "Display the second top label over the recovered image.")
    ]
    if errors == 2:
        steps.extend([
            ("The catch", "Looks perfect, right? Two pieces are actually in the wrong spots. Can you find them?",
             "Leave a beat for the viewer to inspect the reconstructed picture."),
            ("Check the original", "Right here. Swap those two, and every piece matches the original.",
             "Magnify the two discrepancies, then swap them using the answer key. Label the correction.")
        ])
    elif errors:
        steps.append(("Check the original", f"Here's the catch. {errors} pieces landed in the wrong spots.",
                      "Mark the differing positions before revealing the original."))
    else:
        steps.append(("Check the original", "I checked every single position against the original. A perfect match.",
                      "Compare the recovered layout with the source grid."))
    steps.append(("Replay", "How early did you see it?" if trial["sample"] else "What was your first guess?",
                  "Reveal the original, then return to the scrambled input for a loop."))
    return plan.validate(dict(language="en", format="short",
        title=reference.tile_title(trial["side"], trial["sample"]),
        thumbnail="Before AI?", tags=["computer vision", "jigsaw puzzle", "MobileNet"],
        angle="Play against a local image classifier, then check the edge solver against the original.",
        description=(f"One square crop. {size:,} upright tiles. Can you identify the {noun} before the reveal?\n\n"
                     f"MobileNet V2 classified the shuffled and rebuilt images. A separate program matched "
                     f"tile borders. Motion illustrates the recorded join order. We compared "
                     f"positions against the original after solving. One selected run, seed {trial['seed']}.\n"
                     + credit),
        sources=[url, MODEL] if url else [MODEL],
        scenes=[dict(heading=h, narration=n, visual=v) for h, n, v in steps]))


def measure(image, side, seed, work):
    root = directory()
    for name, (_, digest) in RESOURCES.items():
        if name == "fox.jpg" and image:
            continue
        if not (root / name).is_file():
            raise ValueError("Run setup-vision first or set BTC_VISION_DIR.")
        models.verify(root / name, digest)
    source = image.resolve(strict=True) if image else root / "fox.jpg"
    if source.suffix.lower() not in (".png", ".jpg", ".jpeg") or source.stat().st_size > 32_000_000:
        raise ValueError("Use a local JPEG or PNG up to 32 MB")
    if not 0 <= seed < 2**32:
        raise ValueError("Choose a 32-bit unsigned seed")
    if not shutil.which("node"):
        raise ValueError("Install Node.js and the motion dependencies.")
    audio.execute(["node", str(HERE / "prepare.cjs"), str(source), str(side), str(seed)], work)
    trial = plan.load(work / "trial.json")
    trial.update(sample=image is None, guesses=classify(root, work),
                 input_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                 model="MobileNet V2, ONNX opset 12", model_sha256=RESOURCES["mobilenet.onnx"][1],
                 method="Greedy seam matching. Unconnected tiles fill holes in input order.",
                 comparison="Exact tile positions against the square crop, after solving.")
    trial["correct"] = evaluate(trial)
    plan.dump(work / "trial.json", trial)
    return trial


def run(args):
    if args.out.exists():
        raise ValueError("Choose a fresh --out folder")
    if args.photo and not args.credit:
        raise ValueError("Supply --credit for your permitted photo")
    brief = args.reference
    if not brief and not args.photo and args.grid == 28 and args.seed == 42:
        brief = HERE.parents[1] / "references/reference.json"
    decision = reference.select(brief, "local-jigsaw") if brief else None
    if decision:
        spec = decision["selected"]["run"]
        if args.photo and args.photo.stat().st_size > 32_000_000:
            raise ValueError("Photo exceeds 32 MB")
        photo_id = hashlib.sha256(args.photo.read_bytes()).hexdigest() if args.photo else "sample"
        if spec != dict(grid=args.grid, seed=args.seed, photo=photo_id):
            raise ValueError("The selected experiment does not match the grid, seed or source photo")
    cfg = voice.resolve(voice.Voice(engine="kokoro", language="en", speaker=args.speaker,
                                   speed=args.speed, music="glow", music_db=-15))
    audio.preflight(cfg, voice.GLOW)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        trial = measure(args.photo, args.grid, args.seed, work)
        credit = args.credit if args.photo else "Photograph by A. Falgoust, Grand Teton National Park / NPS."
        script = story(trial, credit, args.source if args.photo else SOURCE)
        if decision:
            if (decision["selected"]["title"] != script["title"]
                    or (args.photo and spec["photo"] != trial["input_sha256"])):
                raise ValueError("The result changed the selected experiment")
            decision["rendered_title"] = script["title"]
        result = bundle.build(script, args.out, True, cfg=cfg, music=voice.GLOW,
                              experiment=work, decision=decision)
    return dict(**result, predictions=trial["guesses"], correct=trial["correct"], total=args.grid**2)


def sound_design(track, timeline, two):
    """Layer original synthesized interface sounds under the speech/music mix."""
    import wave
    import numpy as np
    with wave.open(str(track), "rb") as wav:
        params = wav.getparams()
        samples = np.frombuffer(wav.readframes(params.nframes), dtype="<i2").astype(float).reshape(-1, 2)
    rng = np.random.default_rng(42)

    def cue(at, hz, end, length=.14, volume=.09, noise=0):
        i = round(at * params.framerate)
        t = np.arange(min(round(length * params.framerate), len(samples)-i)) / params.framerate
        phase = hz*t + (end-hz)*t*t/(2*length)
        env = np.minimum(1, t*450) * (1-t/length)**2
        y = np.sin(2*np.pi*phase) + noise*rng.standard_normal(len(t))
        samples[i:i+len(t)] += (y*env*volume*32767)[:, None]

    def at(i, fraction=0):
        a,b = timeline[i]
        return a + (b-a)*fraction

    for j in range(3):
        cue(at(0,.27+j*.25), 1020, 680, .09, .044)
    cue(at(1,.39), 220, 65, .42, .11, .13)
    cue(at(2), 80, 320, .38, .069, .62)
    cue(at(3,.72), 1230, 340, .15, .12, .32)
    for j in range(40):
        cue(at(4, .94*(j/40)**.7), 340+j*22, 126+j*9, .06, .038, .3)
    for j,note in enumerate([659,831,988]):
        cue(at(5,.54)+j*.086, note, note, .45, .05)
    if two:
        cue(at(7), 520, 360)
        cue(at(7,.5), 1100, 630, .17, .097, .33)
    cue(at(-1,.58), 300, 75, .41, .05, .6)
    with wave.open(str(track), "wb") as target:
        target.setparams(params)
        target.writeframes(np.clip(samples, -29000, 29000).astype('<i2').tobytes())


def render(root, stage, data, lines, cfg, music):
    trial = plan.load(root / "trial.json")
    clock = dict(timeline=[[a, b] for a, b, _ in data], lines=lines)
    plan.dump(root / "clock.json", clock)
    dry, track = stage / "narration.wav", root / "stereo.wav"
    audio.stem(data, dry)
    audio.mix(root, dry, data[-1][1], cfg, music, track)
    sound_design(track, clock["timeline"], len(trial["wrong"]) == 2)
    encoder = ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
               "-video_size", "1080x1920", "-r", "24", "-i", "pipe:0", "-i", str(track),
               "-c:v", "libx264", "-threads", "4", "-preset", "veryfast", "-crf", "17",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
               str(stage / "video.mp4")]
    with subprocess.Popen(["node", str(HERE / "motion.cjs")], cwd=root,
                          stdout=subprocess.PIPE) as frames:
        try:
            subprocess.run(encoder, stdin=frames.stdout, check=True, timeout=600)
            if frames.wait(timeout=10):
                raise ValueError("Motion renderer failed")
        except subprocess.CalledProcessError:
            frames.kill()
            raise ValueError("The video encoder failed") from None
        except BaseException:
            frames.kill()
            raise
    for name in ("thumbnail.jpg", "trial.json", "scrambled.png", "recovered.png", "original.png"):
        shutil.copyfile(root / name, stage / name)
