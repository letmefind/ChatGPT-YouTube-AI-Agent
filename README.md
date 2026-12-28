![Brief to Cut for ChatGPT. A lighthouse stands against a rising moon.](docs/header.png)

# ChatGPT YouTube AI Agent

**Brief to Cut** turns a question into a script, a shot list and a video you can review. Plan an entire series in ChatGPT or Codex. A local worker can render episodes and Shorts, upload approved cuts to your YouTube channel and schedule their release.

**[Download the ChatGPT plugin](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/brief-to-cut.zip)** &nbsp; · &nbsp; **[Get the channel planner](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/planner.html)** &nbsp; · &nbsp; [Watch a 25-second Short](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4) &nbsp; · &nbsp; [فارسی](README.fa.md)

## Choose your workflow

| Workflow | Best for | First step |
| --- | --- | --- |
| **Simple Mode** | One request in ChatGPT, including a full episode plus Shorts | [Try the prompt](#1-start-with-a-question). If chat delivers your MP4s, you’re done. |
| **Automation Mode · Existing MP4s** | Schedule videos you already made | [Prepare the calendar](#3-plan-an-episode-and-three-shorts), then [import your files](skills/brief-to-cut/references/channel.md#use-an-existing-mp4). No second render. |
| **Automation Mode · New series** | Recurring builds from original ideas, with optional scheduled uploads | [Set up the worker](skills/brief-to-cut/references/channel.md#1-install-the-local-tools). Choose your own plans and media or opt into paid generation. |

## Which model should I use?

**In ChatGPT**, start with **GPT-6.3 Astra · Medium** for an episode. Try **GPT-6.2 Sol · High** on the same opening for comparison. **Astra · Light** is useful for quick ideas. Select the level in your own model picker if available. The plugin cannot change it.

**In Automation Mode**, import existing MP4s without a generation API, or choose a preset for paid generation.

| Preset | Writing | Illustrations | Good starting point for |
| --- | --- | --- | --- |
| `auto` | Astra for episodes, Sol for Shorts | Sunburst for episodes, Flare for Shorts | One episode plus three Shorts |
| `quality` | GPT-6.3 Astra · High | GPT Image 2.6 Sunburst · High | Complex explanations and detailed scenes |
| `balanced` | GPT-6.2 Sol · Medium | GPT Image 2.6 Flare · Medium | A regular series |
| `economy` | GPT-6.1 Terra · Medium | GPT Image 2.6 Flare · Low | Rough cuts and tests · CLI default |

**Optional cloud voice** uses [GPT-Realtime-2.1 mini](docs/voice.md#openai). Try `marin` and `cedar` with the same line. The worker checks the returned transcript against the script. Listen for changes in pronunciation, numbers and pacing before you approve a cut.

[Model guide and sources](skills/brief-to-cut/references/model-guide.md) · [Voice choices](docs/voice.md) · [Costs and permissions](docs/guide.md#from-brief-to-review-in-one-command)

These are recommendations as of December 28, 2026. A stronger script model can help structure a story. Showing the actual change on screen still takes the right footage, animation and edit. Test the first 30 seconds before committing to a full episode.

## 1. Start with a question

1. Download [brief-to-cut.zip](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/brief-to-cut.zip) and keep it zipped.
2. On ChatGPT web, choose **Plugins → Add ZIP file** if available. Select the ZIP and enable **Brief to Cut**. You can also [use a plain chat prompt](docs/start.md) or [install in Codex](docs/guide.md#chatgpt-and-codex).
3. Paste this request, then replace the question with your own.

> Why does the moon look tiny in my phone photos? Make an eight-minute English video for beginners and three standalone Shorts. Open with two shots of the same lighthouse. Keep the tower the same size and show why the moon changes. Give each Short a different experiment. List the footage I need and flag any claim that needs a source. Verify the opening, narration and captions. Deliver four reviewed MP4s if your tools support it. Otherwise return the plans and missing assets. Stop before any paid API calls or uploads.

[![Three views of a lighthouse. Moving the camera and matching the framing changes the apparent size of the moon.](docs/short.jpg)](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4)

[Read the sample storyboard](skills/brief-to-cut/references/example.json) · [Download the sample project](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-review.zip) · [Try a visual experiment](docs/experiment.md)

**Choose a look and voice.** Download [Director](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/director.html) for **Auto** or **Ask me** mode, shot style and duration. Open [Voice Studio](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/voice-studio.html) to compare nine voice samples and save a profile. Both pages work offline. For a finished MP4, you also need a rendering environment and permission to use your media.

## 2. Make your first video

**Already have the MP4s from chat?** Watch them and download them. Skip this local demo. If you also want automatic uploads, continue to [the calendar](#3-plan-an-episode-and-three-shorts).

Install [Git](https://git-scm.com/downloads), [Python 3.10+](https://www.python.org/downloads/) and [FFmpeg with captions](docs/guide.md#render-the-sample). Open a terminal. On Windows use `py -3` in place of `python3`.

~~~sh
git clone https://github.com/letmefind/ChatGPT-YouTube-AI-Agent.git
cd ChatGPT-YouTube-AI-Agent
python3 agent.py demo --render --out runs/first
~~~

Open **`runs/first/index.html`** to play the sample and inspect the shots. The sample uses the included images and starts silent. For a storyboard without FFmpeg, run `python3 agent.py demo` and open `runs/demo/index.html`.

**Want narration?** Follow [local voice setup](docs/voice.md#local-neural-speech), then run these two commands in the activated environment.

~~~sh
python3 agent.py preview --voice kokoro --speaker af_heart --speed 0.96 --music glow --out runs/listen
python3 agent.py demo --profile runs/listen/voice.json --render --out runs/narrated
~~~

Compare synthetic narrators in [American English](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4), [British English](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-uk.mp4) and [Spanish](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-es.mp4). For your own episode, follow the [footage and animation guide](skills/brief-to-cut/references/direction.md) or continue with a series.

## 3. Plan an episode and three Shorts

[Download planner.html](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/planner.html) and open it in a browser. Enter **one idea per line**, select a time zone and set how many days to wait before starting the next idea. Set the episode to seven days and a Short to two for different frequencies. Each video has its own length, day, time and repeat interval.

**Example for a three-day cycle** · All times follow the selected time zone.

| Video | Length | Start building | Upload privately | Go public |
| --- | ---: | --- | --- | --- |
| Episode · 16:9 | 8:00 | Day 0 · 08:00 | Day 0 · 16:00 | Day 0 · 19:00 |
| Short 1 · Reveal | 0:35 | Day 0 · 10:00 | Day 0 · 17:00 | Day 0 · 21:00 |
| Short 2 · Misconception | 0:40 | Day 1 · 08:00 | Day 1 · 12:00 | Day 1 · 18:00 |
| Short 3 · Experiment | 0:45 | Day 2 · 09:00 | Day 2 · 14:00 | Day 2 · 19:00 |

The planner labels the first day **Day 0**. Idea two starts on **Day 3**. The queue stops when it runs out of ideas. For a private trial, select **Keep private** on every row.

1. Select the workflow in the planner. For Simple Mode, use **Copy ChatGPT brief**. For Automation Mode, follow the [one-time setup](skills/brief-to-cut/references/channel.md#1-install-the-local-tools), choose **Save schedule.json** and put it beside `agent.py` in the checkout.
2. Generate one folder per video and check your calendar.

~~~sh
python3 agent.py channel prepare runs/channel --from-file schedule.json
python3 agent.py channel plan runs/channel
~~~

3. [Import finished videos](skills/brief-to-cut/references/channel.md#use-an-existing-mp4) or [build new cuts](skills/brief-to-cut/references/channel.md#4-build-the-videos). The planner displays a suggested API flag. Pass it to the build command if you want that preset. The calendar never enables spending or starts a worker.

**Example for one finished episode.** Use the actual path, title and credits. This copies the file into a fresh slot, checks it locally and waits for review.

~~~sh
python3 agent.py channel import runs/channel 001-main "episode.mp4" --title "Why the moon looks tiny" --description "A comparison of two camera positions."
~~~

For an API series, [compare presets and preview the costs](skills/brief-to-cut/references/model-guide.md#choose-what-to-pay-for). Your ChatGPT subscription and paid API usage have separate billing.

## 4. Connect YouTube and approve a cut

**[Step-by-step Google setup and private test](skills/brief-to-cut/references/channel.md#5-connect-your-youtube-channel)**

1. Enable the YouTube Data API for your Google Cloud project. Download a Desktop app OAuth client and sign in through your browser. Check the channel name and ID. Keep credentials outside the repository and chat.
2. Watch each finished video. Review the title, description, audience, synthetic media choice and release time. Approve only the exact submission you want.
3. From the project folder, start the upload worker and leave it running.

~~~sh
python3 agent.py channel watch runs/channel --upload
~~~

At the next check after the upload time, the worker sends the approved MP4 and metadata privately. If you chose a public time, it requests that release from YouTube. Check **YouTube Studio → Content** and the job’s `receipt.json`. A changed video or schedule needs a fresh review.

**Your computer must be awake for local work.** Once Studio confirms the schedule, YouTube handles release. The plugin alone does not run in the background. The [channel guide](skills/brief-to-cut/references/channel.md) covers private practice, automatic builds, late starts, cancellation and recovery.

## Explore the toolkit

| I want to… | Open |
| --- | --- |
| Write a stronger opening, compare titles or analyze retention | [11 creator workflows](skills/brief-to-cut/references/playbook.md) |
| Use real footage, source-backed charts, maps and a specific runtime | [Director](skills/brief-to-cut/references/direction.md) |
| Reproduce an edit across model changes | [Freeze and replay](skills/brief-to-cut/references/direction.md#replay-a-saved-edit) |
| Race an image classifier with 784 shuffled tiles | [Watch the experiment](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.4.0/visual-experiment.mp4) · [Run it yourself](docs/experiment.md) |
| Check optional services, data use and costs | [Production guide](docs/guide.md#from-brief-to-review-in-one-command) |

English is the default. Speech support varies by engine. Choose the script, captions and metadata language when you start.

[English](docs/languages.md#english) · [Español](docs/languages.md#español) · [Français](docs/languages.md#français) · [Deutsch](docs/languages.md#deutsch) · [Português do Brasil](docs/languages.md#português-do-brasil) · [Svenska](docs/languages.md#svenska) · [العربية](docs/languages.md#العربية) · [فارسی](README.fa.md)

---

[Releases](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases) · [Contributing](docs/guide.md#privacy-and-development) · [MIT license](LICENSE)

To upgrade a downloaded plugin, import the new ZIP. The 21 opening structures come from [Jake Schincariol’s YouTube Agent Skill](https://github.com/jakeschincariol/youtube-agent-skill) under its [MIT notice](skills/brief-to-cut/references/LICENSE-hooks.txt). Brief to Cut is independent of OpenAI and YouTube.
