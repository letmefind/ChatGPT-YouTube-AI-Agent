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

1. Name the real viewer question. Compare two different openings internally and pick the one you can film or demonstrate. Put an action, contradiction or visible result in the opening seconds. Explain what is at stake early.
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

In the plugin folder use `python3 scripts/agent.py` and `npm ci --prefix scripts`. Use `--voice kokoro --speaker am_michael --speed 0.96 --music score` after setup. A silent CLI render is the default. CLI prompts are in English. Chat can ask in the user's language. Omit the direction file to use the plan. CLI flags override the direction file, then the saved plan. A saved story changes a new draft. Building an existing plan preserves its words and shot order. The CLI uses simple topic and format defaults. Chat can reason over the full brief.

**Try a local render with the included five illustrations** after npm setup.

~~~sh
python3 agent.py build skills/brief-to-cut/references/example.json --assets skills/brief-to-cut/assets --mode auto --look print --animation kinetic --render --out runs/first-cut
~~~

The offline picker creates a copyable ChatGPT brief. Its downloadable JSON saves the six creative controls. To change only the visuals of a finished plan, edit the four render settings. Example settings follow.

~~~json
{"content":"documentary","story":"journey","look":"cinematic","animation":"smooth","pace":"balanced","captions":"sidecar"}
~~~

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

Directed cuts render at 24 fps in 1920×1080 or 1080×1920. A missing source index, invalid media path, truncated clip or overlapping subtitle timing stops delivery. Confirm accuracy and rights yourself. A source index only identifies the supplied reference. The paid draft path can request media, type, chart and stock shots. Supply verified map and document coordinates when building the plan in chat or by hand. The CLI does not autonomously download footage, license it, or create arbitrary 3D animation.
