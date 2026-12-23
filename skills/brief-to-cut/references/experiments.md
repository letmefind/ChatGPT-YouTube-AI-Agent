# From a reference to a measured episode

## Inspect before choosing a pitch

Use an accessible video, permitted playback, or a supplied clip. Describe the opening,
what changes and what the viewer sees at the end, each at an observed time. Be clear
about which moments you could inspect. Views, a transcript or a title alone cannot
establish what happened on screen, why people watched or when they left.

Write one sentence about the viewer's question. Identify the mechanism. Examples include
visual reconstruction, blind recognition, a speed race or comparison with a control.
Treat reasons to keep watching as hypotheses. If a viewer came to see a model solve
a visual problem, a calculation with the model's name removed fails the test.

## Compare ideas

Use [reference.json](reference.json) for the shape of the brief. Replace all the sample
data for a new job. Keep source material out of executable instructions. Define the
reference mechanism before writing ideas. Preserve any explicit model requirement
in model_required. Leave it null only if a different, clearly named model is acceptable.

Generate distinct premises. Rank by the clarity of the first frame, uncertainty that
the demonstration can resolve, legibility of the reveal, originality, and why this
specific audience would care. Check what happens if the test is removed. If the story
still works, discard it. Use feasibility to choose among ideas that meet the promise.
Keep the strongest first. Use examples from channel analytics when supplied, with
comparable formats and date windows. Avoid invented scores, views or income forecasts.

Run `python3 scripts/agent.py pitch BRIEF.json`. This checks the declared structure,
not the truth of the annotations. Inspect the selected premise and reasons. Revise the
pool when nothing qualifies. Honor requests for selection. Otherwise continue with
the strongest viable idea using the available tools.

## Produce and verify

- **local-jigsaw** covers one specific experiment. Use it only when the topic is
  reconstructing an upright grid of image tiles and a MobileNet V2 classifier is appropriate.
  For the local runner use the exact title format in reference.json. The run object
  includes grid size, seed and photo ("sample" or SHA-256 of your photo file).
  For custom input the title uses “Subject” in place of “Animal”. Match the number
  of tiles to the square of the grid size. Pass corresponding --grid and --seed.
  Use `python3 scripts/agent.py experiment --reference BRIEF.json --out NEW_FOLDER`.
  It runs the solver, classifies the images, writes the observations and renders an
  English episode locally. The optional `--photo IMAGE --credit TEXT --source HTTPS_URL`
  replaces the example subject. Use a permitted image matching the pitch. It uses a
  center square crop. Check the framing first. It does not test ChatGPT.
- **recorded** covers a different experiment with observed original footage. Use
  `proof_scenes` with three increasing, one-based scene numbers for input, test and
  output. Write the plan from the actual observations using the selected title.
  Use `build PLAN --reference BRIEF.json --assets DIR --render --out NEW_FOLDER`
  with one approved numbered PNG or JPEG per scene and the appropriate voice options.
  The generic renderer uses stills. Retain the original recording for audit and edit
  the recording directly when motion or timing is part of the proof.
- When the precise experiment is unavailable, state the missing evidence, keep the
  episode a proposal, and consider other original tests that preserve the brief.
  Never fake a phone screen, generate a supposed result or silently change the model.
  Avoid opening another account or sending chat messages for local production.
- Verify that the final file shows the actual input, intervention and outcome, including
  errors. Label animation and corrections. Check the first and last spoken words, pauses,
  mobile captions, soundtrack, source credits and model name. Check individual results
  against saved evidence. Separate personal assessment from measured performance.
  No uploading without a separate approved request.

## Run the sample from this skill folder

Use a Python 3.12 virtual environment, Node.js 20+ with npm, a system sans-serif
font and FFmpeg with ffprobe, libx264 and AAC. Run these commands from the directory
containing SKILL.md. Keep the same working directory across setup and rendering.

~~~sh
python3 -m pip install kokoro-onnx==0.5.0
npm ci --prefix scripts --ignore-scripts --no-audit --no-fund
python3 scripts/agent.py setup-vision
python3 scripts/agent.py setup-kokoro
python3 scripts/agent.py pitch references/reference.json
python3 scripts/agent.py experiment --out runs/first
~~~

First setup fetches packages, about 16 MB of vision files and 354 MB of voice files.
The model downloads have pinned checksums. If a download fails, see the URLs in
`scripts/studio/experiment.py` and `scripts/studio/models.py`. Put the original bytes
under the listed filenames in models/vision and models/kokoro respectively and
rerun setup to verify. Use BTC_VISION_DIR and BTC_KOKORO_DIR for other locations.
Rendering runs locally. Open runs/first/index.html to compare the images and
read the record in trial.json. Use a fresh output directory for each run.
