# Direct a cut

**Auto** is the default. Keep the creator's explicit choices. Infer the rest from the subject, audience and available evidence. Continue through review without creative approval stops. **Ask me** groups open questions into one message. Recommend a choice for each and wait for the answers. Skip decisions already made. A preference never grants permission to publish, to pay or to reuse a third party's media.

Ask about the intended viewer, length, language, accent and supplied assets only when they affect the result. Then offer the creative controls below. A creator can reply in ordinary language or share a direction JSON and a separate voice profile.

| Control | Choices besides auto | What changes |
| --- | --- | --- |
| content | documentary, explainer, tutorial, news, experiment | The editorial task, evidence and recommended structure |
| story | mystery, journey, cause-effect, step-by-step, comparison | Order of revelations in a new draft |
| look | cinematic, electric, print | Typeface, palette, photo tint and illustration instructions |
| animation | smooth, kinetic, restrained | Camera easing, label entrances and wipes |
| pace | measured, balanced, brisk | Target shot length in the script, pauses in the cut and score tempo |
| captions | burn, sidecar | Permanent text or selectable MP4 track. Both export SRT. |

## Direct the story before rendering

1. Name the real viewer question. Compare three different openings and pick the one you can film or demonstrate. Put an action, contradiction or visible result in the opening seconds. Explain what is at stake early.
2. Build the middle around evidence. A journey follows one object. A comparison holds conditions constant. A mystery tests an explanation. In a documentary, show the source and what could change the conclusion. In a tutorial, show the outcome and a failure check. In news, separate verified developments from analysis. For experiments use the evidence workflow.
3. Give each scene a distinct job. Write the actual change in framing, subject and timing in visual. Then encode it in shot. A prose instruction alone cannot move anything. Contrast close details, context, location and data. Avoid repeating a layout, stock shot or phrase for filler.
4. Use available research and media tools to gather relevant, permitted originals or public material. Inspect frames and source terms. Record author, date, location, URLs and any reuse requirements in the description or credits. Label illustrations and archive footage. Never substitute simulated images for evidence. Avoid defaulting to a slide deck when assets are missing. Return a precise missing-shot list.
5. Check the completed video at cuts, during movement and at the reveal. Check the opening and closing audio, caption splits, map alignment, visual sources, chart units, possible overlaps and repetitive frames. Fix issues and rebuild. Technical verification cannot judge editorial quality.

## Run locally

From the repository root, install Python 3.10+, Node.js 20+ with npm, FFmpeg and ffprobe. Use the existing locked dependency. NumPy is needed for the optional original score. Local Kokoro has its own setup. Use fresh output paths.

~~~sh
npm ci --prefix skills/brief-to-cut/scripts
python3 agent.py direct --out runs/director.html
python3 agent.py draft "Why did freight costs change?" --mode ask --format wide --out runs/prompt.md
python3 agent.py draft "Why did freight costs change?" --mode auto --story journey --look cinematic --out runs/short.md
python3 agent.py build runs/plan.json --assets runs/media --render --direction runs/direction.json --out runs/review
~~~

In the plugin folder use `python3 scripts/agent.py` and `npm ci --prefix scripts`. Use `--voice kokoro --speaker am_michael --speed 0.96 --music score` after setup. A silent CLI render is the default. CLI prompts are in English. Chat can ask in the user's language. Omit the direction file to use the plan. CLI flags override the direction file, then the saved plan. A saved story changes a new draft. Building an existing plan preserves its words and shot order unless you explicitly compare opening lines. The CLI uses simple topic and format defaults. Chat can reason over the full brief.

**Try a local render with the included five illustrations** after npm setup.

~~~sh
python3 agent.py build skills/brief-to-cut/references/example.json --assets skills/brief-to-cut/assets --mode auto --look print --animation kinetic --render --out runs/first-cut
~~~

The offline picker creates a copyable ChatGPT brief. Its downloadable JSON saves the format, optional runtime and six creative controls. To change only the visuals of a finished plan, edit the four render settings. Example settings follow.

~~~json
{"content":"documentary","story":"journey","look":"cinematic","animation":"smooth","pace":"balanced","captions":"sidecar"}
~~~

## Requested runtime

Generate this version of the picker with `python3 agent.py direct --out runs/runtime.html`. Use the Auto shortcut for an open length, or enter whole seconds, `12:30`, `1:15:00` or `1h15m`. The time estimates guide the first draft. Actual delivery depends on the voice, language, pauses and edit.

~~~sh
python3 agent.py draft "How did container ships change ports?" --format wide --duration 12:30 --out runs/ports.md
python3 agent.py draft "How a crane works" --format vertical --duration 5m --out runs/cranes.md
python3 agent.py build runs/ports.json --duration 12:30 --assets runs/footage --render --voice files --out runs/ports
~~~

Use your own reviewed plan and permitted media for the build. Include numbered voice recordings for `--voice files`. A writing prompt is not a storyboard. In chat, save the storyboard JSON before building. The exported profile can supply the format for a new draft. The plan controls the format of an existing edit. Explicit timing overrides a saved target. Use `--duration auto` to remove it. In a plan use an integer such as `"duration": 750` inside `direction`.

- With no format, a new draft over 180 seconds defaults to wide. Short is 9:16 with a 180-second ceiling. Vertical keeps 9:16 for longer cuts. YouTube can classify shorter vertical videos as Shorts.
- Optional paid writing splits the requested runtime into sections of at most 120 seconds. A 12:30 draft uses seven model calls. Supply the duration explicitly for multiple paid writing calls. Cloud voice and images can incur additional per-shot charges. Source links must be provided in the original notes.
- Time the voice before final export. The renderer adjusts pauses on a 24 fps clock. When a target requires cutting speech or padding the video, it reports how much to add or remove. Rewrite the affected material, update caption phrases and clips, then rebuild. A silent preview uses estimated reading time.
- The directed renderer processes parts at shot boundaries and joins them with one audio encode. Keep adequate free disk space for parts and the master. The score starts a new phrase per part. Interrupted renders currently restart. The dedicated photo experiment has its own fixed sequence.
- Review the report for the requested duration, frame error, video clip time and longest stretch without a video clip. A 30-second documentary warning is an editorial prompt. Intentional animation can be the best explanation.
- Keep all required credits. When the upload description exceeds the byte limit, the local review retains the full text. Shorten the upload metadata before sending. [YouTube upload limits](https://support.google.com/youtube/answer/71673?hl=en) apply separately from local production.

## Choose the opening and the footage

Give each scene an optional `beat`. Choose among `hook`, `answer`, `setup`, `evidence`, `turn`, `consequence` and `payoff`. For a forecast, put a dated central estimate in the first two shots. Follow the key assumption to an observable test. For a mystery, leave the reveal where it earns its place. The first-answer clock uses the start of the shot marked `answer`.

In chat, draft three openings and choose the one that best fits your evidence. To compare alternatives for **the same first shot**, save one to five approved lines as a JSON array in `openings.json`. Add `--openings openings.json` to `build`. The current line wins ties. The local heuristic rewards topic words, brevity, a question or digits and penalizes common English greetings. Read the selected line for accuracy and continuity. This option changes the script and resets first-shot caption phrases if a different line wins. It is unavailable with recorded narration or a recorded experiment.

For an unassigned clip, add this object inside the scene as `shot`. Use specific search terms. For evidence of a particular event, identify and verify the actual footage and set `file` yourself.

~~~json
{"kind":"media","query":"oil field","transition":"cut"}
~~~

Use `source` to search Wikimedia Commons. It sends the terms or page IDs to Commons. With `--plan`, it extracts only the queries of unassigned media shots. Read the terms first if the plan contains private information. Choose one of these commands with a fresh output folder.

~~~sh
python3 agent.py source --plan runs/plan.json --out runs/search
python3 agent.py source "oil field" --take 2 --out runs/field
python3 agent.py source --page-id 90130771 --take 1 --out runs/well
~~~

By default the command saves metadata in `candidates.json` and leaves `catalog.json` empty. Use up to 20 terms or IDs and request up to 10 downloads per batch. Only WebM candidates marked public domain or CC0 with creator metadata, at least 720 pixels on the shorter side and at most 128 MiB per file qualify. Each batch budgets 256 MiB of video. Results depend on the search service. Review its warnings, the source page, usage rights, location, dates and the actual frames. Label illustrative material. Omit rejected items from the catalog.

For local footage, create your own catalog. Place clips in the assets folder and put each in-point in seconds in a separate row. Replace the illustrative URL and credit below.

~~~json
[{"file":"pumps.mp4","terms":"oil field pumps","start":4.5,"source":"https://example.org/film","credit":"Creator and year","license":"Permission from creator"}]
~~~

~~~sh
python3 agent.py build runs/plan.json --assets runs/field --catalog runs/field/catalog.json --render --freeze --out runs/review
~~~

This command assumes the folder includes every required asset. Use `--voice` or `--profile` for spoken audio. The catalog matches query words locally and uses catalog order for ties. It requires two thirds of the distinct keywords and at least two matches for multiword queries. It tries alternatives for short, unreadable, dark, nearly still or overlapping footage. Different edits of the same original can escape duplicate checks. Provide a different in-point, a new shot or an explicit file when needed. A matching phrase cannot prove who or what is on screen. Check `footage.json` for decisions. Cloud speech may already have run if a clip fails the final duration check.

For a still, use `"framing":"wide"`, `"detail"` or `"pullback"` with an optional `pin` instead of manual camera coordinates. For the finished cut, read the review page and `report.json`. The checks sample three frames per second for near-black and low-motion intervals. They also flag repeated writing, long stretches without footage, possible timing issues and late marked answers. Intentional holds are valid. Inspect each flagged section and correct accidental problems before delivery.

## Replay a saved edit

Different writing models and repeated drafts can change the script, imagery and pacing. Reuse the same direction and voice profiles to keep the style close. For a particular edit, add `--freeze` to a directed render. Keep the whole `replay` folder. It contains the chosen plan, full source media, processed voice takes, caption timing, music inputs, frame counts and file hashes. It may include unused portions of private recordings. Check permissions before sharing it.

~~~sh
python3 agent.py replay runs/review/replay --out runs/rebuilt
~~~

Replay runs offline with the renderer dependencies and any score dependencies installed. It does not call a chat, media or speech model. It checks files against the lock and compares the new MP4 with the original in `verification.json`. Hashes detect changes relative to the supplied lock. Use trusted bundles. Fonts, platform, renderer and encoder versions may affect bytes. Keep the original MP4 when identical distribution matters. To revise a cut, copy the plan and use `build` with the replay folder as assets. Generate matching voice takes for edited lines.

## Shot contract

Add a top-level `direction` object and a `shot` object to each scene of example.json. Keep heading, narration and visual. Optional scene-level `phrases` is a list of caption strings whose words must exactly equal the narration. Timing inside the scene is estimated unless a valid provider alignment is available.

All shots accept title, label, detail, source (1-based position in sources), credit and transition (cut, wipe, fade). Use a short label for context, a large title for a reveal and a credit for provenance. Use align (left, center, right) on media and type. Each example is an independent shot object. Replace illustrative data with verified values.

~~~json
{"kind":"media","file":"terminal.mp4","start":4.2,"zoom":1.1,"label":"ARCHIVE","credit":"Creator and year","transition":"fade"}
~~~

Local MP4, MOV and WebM clips are center-cropped, trimmed to narration length and muted. A short clip fails. For PNG and JPEG, use camera and pin instead of start or zoom. With no file specified, supply one numbered file such as 01.mp4 or 03.jpg per media shot. Optional delay postpones the text in seconds. Use flat, simple filenames inside the assets folder. Keep source audio separately if needed.

~~~json
{"kind":"media","file":"port.jpg","camera":[0.5,0.5,1,0.4,0.3,1.8],"pin":[0.42,0.32],"title":"The port","align":"right","delay":0.6}
~~~

Camera contains start and end center X, center Y and zoom. Coordinates are fractions from the top left. Zoom 1 fills the frame. A document uses the same camera and a normalized highlight rectangle [left, top, width, height]. Check that the selected region stays visible above the titles.

~~~json
{"kind":"document","file":"table.png","source":1,"title":"The estimate","highlight":[0.33,0.12,0.2,0.04],"credit":"Source and date"}
~~~

Use a north-up equirectangular image for maps. Bounds are west, south, east and north in degrees. The main route draws progressively, via is a dashed comparison, places are [longitude, latitude, label]. Use actual geography, verify placements and mark schematic paths. Frame the region separately for vertical output.

~~~json
{"kind":"map","file":"coast.jpg","source":1,"bounds":[47,20,63,31],"route":[[56.36,25.19],[57.5,25],[58.2,24.8]],"places":[[56.36,25.19,"Fujairah"]],"credit":"Schematic route"}
~~~

A chart draws an evenly spaced series with 2–12 ordered points. Supply a sensible axis range and legible units. Use equal time intervals, fewer labels on mobile and clearly distinguish scenario or forecast from observation.

~~~json
{"kind":"chart","source":1,"title":"Rainfall","label":"OBSERVED","detail":"Monthly total in mm","points":[["May",32],["June",18]],"range":[0,45],"credit":"Station and year"}
~~~

The stock shot illustrates accumulating liquid. Its fill level is schematic. Type is a brief kinetic intertitle. All-type cuts are refused.

~~~json
{"kind":"stock","source":1,"title":"Supply exceeds demand","detail":"Excess flows into storage","credit":"Illustration"}
~~~

~~~json
{"kind":"type","title":"What changed?","transition":"wipe"}
~~~

Directed cuts render at 24 fps in 1920×1080 or 1080×1920. A missing source index, invalid media path, truncated clip or overlapping subtitle timing stops delivery. Confirm accuracy and rights yourself. A source index only identifies the supplied reference. The paid draft path can request media, type, chart and stock shots. Supply verified map and document coordinates when building the plan in chat or by hand. Clip downloads require an explicit source command with a download count. Licensing and custom 3D animation remain separate tasks.
