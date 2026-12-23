# Can you recognize a photo from its pieces?

[Watch the cut](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.4.0/visual-experiment.mp4) · [Brief to Cut](../README.md) · [Reference procedure](../skills/brief-to-cut/references/experiments.md)

The [reference Short](https://www.youtube.com/shorts/qL8W2cHw7Gw) asks whether a machine can reconstruct a torn picture. A grocery puzzle loses the visual challenge, the uncertainty about the machine's result and the chance to see its mistakes. Our new episode gives the viewer a head start on a classifier, rebuilds a shuffled photograph and checks every position against the hidden original.

## Try it locally

Use a repository checkout. For an extracted plugin ZIP, [follow the commands in the skill folder](../skills/brief-to-cut/references/experiments.md#run-the-sample-from-this-skill-folder) instead. You need Python 3.12, Node.js 20+ with npm, a system sans-serif font such as DejaVu Sans and [FFmpeg with ffprobe](guide.md#render-the-sample). Start at the root of the repository.

~~~sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install kokoro-onnx==0.5.0
npm ci --prefix skills/brief-to-cut/scripts --ignore-scripts --no-audit --no-fund
python agent.py setup-kokoro
python agent.py setup-vision
python agent.py pitch skills/brief-to-cut/references/reference.json
python agent.py experiment --out runs/first
~~~

On Windows use `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1` in PowerShell. The setup commands download packages, [local speech files](voice.md#local-neural-speech) and about 16 MB of vision files. They verify the model and photo checksums. Rendering runs locally without API keys. For a second run use a new output directory.

Open `runs/first/index.html`. Use the shot list to seek through the cut. For a different permitted photo use the example below, replacing the path and credit. Check that the central square contains the subject. Grid options are 8, 14, 16, 28 and 32. The experiment has an English script. Use `--speaker bm_george` for a British voice or the default American Heart voice.

~~~sh
python agent.py experiment --photo my-picture.jpg --credit "Photo by the creator" --seed 72 --grid 16 --speaker bm_george --out runs/second
~~~

## Inspect the evidence

| File | What to check |
| --- | --- |
| `selection.json` | When a reference is used, see the timecoded observations, rejected premises and selected test. |
| `scrambled.png` | The shuffled 896 × 896 square, with every piece upright. |
| `recovered.png` | Raw reconstruction before any corrections. |
| `original.png` | The square crop used as an answer key. |
| `trial.json` | Compare `key[order[i]]` to `i` at each zero-based position. Mismatches must equal `wrong`. See the seed, join sequence, model hash and three predictions for each input. |
| `report.json` | Codec and timing checks, frame size, caption count and full decode status. |

The default episode uses one selected photograph and shuffle, seed 42. A greedy program ranks joins by differences between RGB borders and rejects overlaps. It receives the borders of shuffled tiles. Remaining pieces fill gaps in input order. The animation illustrates the join sequence and compresses time. The classifier sees 224 × 224 versions of the shuffled, rebuilt and control images. Its first label is a guess. On this run the program placed 782 of 784 pieces correctly. The final correction uses the answer key. Different images, resampling libraries and grid sizes can change the outcome. This example does not measure typical accuracy or audience appeal.

## Work from a different reference

Inspect the opening, change and reveal in the footage. Replace the sample [brief](../skills/brief-to-cut/references/reference.json) with observations, timestamps and original candidates in priority order. Run `python agent.py pitch my-brief.json`. The first candidate meeting the declared constraints wins. Check the observations yourself. This command does not download the video or judge if annotations are true.

For a matching photo challenge, pass `--reference my-brief.json` to `experiment` with the declared run settings. For an explicit ChatGPT demonstration, set `model_required` to `ChatGPT` and keep the original recorded evidence. Use the [recorded workflow](../skills/brief-to-cut/references/experiments.md#produce-and-verify) for approved stills. The local photo runner cannot stand in for another model. A title search alone cannot establish what viewers saw.

## Sources

- [A. Falgoust, Grand Teton National Park / NPS, via Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Red_Fox_(52098529311).jpg) · Public domain photograph. The animation uses a cropped, shuffled and reassembled version.
- [MobileNet V2, ONNX Model Zoo](https://github.com/onnx/models/tree/main/validated/vision/classification/mobilenet) · [ImageNet class names](https://github.com/pytorch/hub/blob/master/imagenet_classes.txt)
- [Kokoro narration and original Glow music](voice.md)
