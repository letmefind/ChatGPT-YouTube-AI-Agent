![Brief to Cut — A ChatGPT skill for YouTube creators. A lighthouse stands against a rising moon.](docs/header.png)

**Brief to Cut is a ChatGPT skill for YouTube creators.** Turn a viewer’s question into an original script, a shot list and a narrated, captioned video you can review before publishing. Works with Codex, too.

**[Download the plugin](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.6.0/brief-to-cut.zip)** &nbsp; · &nbsp; [Download Voice Studio](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.6.0/voice-studio.html) &nbsp; · &nbsp; [Hear the 25-second demo](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4)

## Choose how your story moves

**[Download the offline Director](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.6.0/director.html)** · [Shot examples and setup](skills/brief-to-cut/references/direction.md)

Start with one question. **Auto** picks the structure and style. **Ask me** invites your choices before the first draft. Preview the look and motion, copy a prompt for ChatGPT or export the direction, layout and target length for another episode.

> Make a 90-second English documentary. Follow a barrel of oil from a field to a port. Use approved archive footage, a map that traces the journey and a chart built from published numbers. Show what could change the forecast. Choose the rest automatically.

The renderer combines full-screen clips, stills, document highlights, moving routes and charts at 1080p. Add an original score that follows the cuts. It needs Node.js, the included npm lockfile, FFmpeg and your permitted media. An incomplete layout preview cannot go through the upload command. No footage is automatically licensed.

### What stays the same across ChatGPT models?

New drafts can change the opening, visual choices and pacing. Save a direction profile to reuse a style. Freeze a finished edit to preserve its script, footage, voice takes and timing.

| Goal | Use |
| --- | --- |
| Set a [target length](skills/brief-to-cut/references/direction.md#requested-runtime) | Enter `90s`, `12:30` or `1h15m` in Director. Long drafts are divided into sections. |
| Find [matching footage](skills/brief-to-cut/references/direction.md#choose-the-opening-and-the-footage) | Search Commons by shot, inspect the candidates and match an approved local catalog. |
| Review the cut | Check the first marked answer, longest gap without footage, repeated lines and possible frozen frames. |
| [Rebuild offline](skills/brief-to-cut/references/direction.md#replay-a-saved-edit) | Use `--freeze` on a directed render, then `replay`. Keep the original master for byte-identical delivery. |

If you installed an earlier ZIP, import the current package to use these commands. A GitHub update does not edit your downloaded copy.

## Can you spot the animal in 784 shuffled tiles?

[Watch the 36-second experiment](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.4.0/visual-experiment.mp4) · [Run it with your own photo](docs/experiment.md) · [Compare the original pitches](skills/brief-to-cut/references/reference.json)

Race an image classifier. A small program rebuilds a photo using only the edges of its pieces. MobileNet V2 guesses twice, before and after the rebuild. The animated replay shows where the program went wrong. The review folder includes the actual input, output and answer key.

> Inspect this reference Short. What question makes the reveal worth waiting for? Design a different test of the same ability. Run it if possible, show the mistakes and give me a narrated cut with the evidence.

## Start with one question

> Why does the moon look so small in photos? Turn this into a 30-second YouTube Short for beginners. Give me two openings and five shots. Show what changes when I step back and zoom in.

[![Three frames from the demo. From farther away, the moon appears much larger beside the same lighthouse.](docs/short.jpg)](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4)

The [sample storyboard](skills/brief-to-cut/references/example.json) pairs every spoken line with a visual direction. [Download the sample project](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-review.zip), unzip it and open `index.html`. Select a shot to play it, then download the script, captions or cover. The sample uses a synthetic voice and the original **Glow** instrumental. It works offline.

## Choose the voice of your channel

Compare nine AI voice samples in [Voice Studio](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.6.0/voice-studio.html). Open the downloaded page in your browser, set the pace and music, and save a reusable voice profile. No sign-in or API key is needed to listen.

| Listen to the same lesson | Narrator | Accent |
| --- | --- | --- |
| [English · 25 seconds](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4) | Heart | American |
| [English · 27 seconds](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-uk.mp4) | George | British |
| [Español · 26 seconds](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-es.mp4) | Dora | Spanish |

Generate new lines with local Kokoro or an optional paid voice provider. The mixer lowers music under speech. Each review includes captions and a separate voice track when narrated. [Set up narration and compare engines](docs/voice.md)

## Use it in ChatGPT

1. Download [brief-to-cut.zip](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.6.0/brief-to-cut.zip). Keep it zipped.
2. On ChatGPT web, open **Plugins → Add ZIP file** if your account has that option. Choose the file and enable **Brief to Cut**.
3. Try the question above or bring your own topic. Specify your audience, language and target length.

If ZIP import is unavailable, [copy this prompt](docs/start.md) into a regular chat. Writing and planning work in chat. Video export requires a runtime with Python and FFmpeg. [Installation details and Codex setup](docs/guide.md#chatgpt-and-codex)

## What can I ask for?

| I want to… | Try asking… |
| --- | --- |
| Find an original angle | “What question do these five trending videos leave unanswered? Design one test I could film.” |
| Improve the first 10 seconds | “Compare these two openings. Cut the setup and show me the first frame.” |
| Choose a title and thumbnail | “Give me three title and cover pairs. Make each promise something the footage actually shows.” |
| Edit a long video | “Use my transcript to find three standalone Shorts. Include start and end times.” |
| Learn from the last upload | “Compare my retention CSV with my transcript. Show the largest drop and one edit worth testing.” |

[Explore all 11 workflows](skills/brief-to-cut/references/playbook.md) · [See the scoring limits](docs/guide.md#editorial-tools)

## Run the sample locally

Python 3.10+ is enough for the interactive storyboard. No account, API key or package installation is required.

~~~sh
git clone https://github.com/letmefind/ChatGPT-YouTube-AI-Agent.git
cd ChatGPT-YouTube-AI-Agent
python3 agent.py demo
~~~

Open `runs/demo/index.html`. With [FFmpeg installed](docs/guide.md#render-the-sample), create a vertical MP4 or try a second language.

~~~sh
python3 agent.py demo --render --out runs/first
python3 agent.py demo --lang es --render --out runs/spanish
~~~

The CLI sample defaults to silence. After [Kokoro setup](docs/voice.md#local-neural-speech), use these commands to hear a preview and render the full video with the same settings.

~~~sh
python3 agent.py preview --voice kokoro --speaker af_heart --speed 0.90 --music glow --out runs/voice
python3 agent.py demo --profile runs/voice/voice.json --render --out runs/narrated
~~~

## Languages

English is the default. Choose a language for the script, captions, metadata and review page. Arabic and Persian use a right-to-left layout. Speech availability varies by engine.

[English](docs/languages.md#english) · [Español](docs/languages.md#español) · [Français](docs/languages.md#français) · [Deutsch](docs/languages.md#deutsch) · [Português do Brasil](docs/languages.md#português-do-brasil) · [Svenska](docs/languages.md#svenska) · [العربية](docs/languages.md#العربية) · [فارسی](README.fa.md)

## Before publishing

The local demo stays on your device. Optional research, AI images and speech use external services and may cost money. A build stops at review. YouTube upload requires a separate command and approval for that cut.

[Production guide](docs/guide.md) · [Data and costs](docs/guide.md#from-brief-to-review-in-one-command) · [Upload controls](docs/guide.md#upload-only-after-review) · [Contributing](docs/guide.md#privacy-and-development) · [MIT license](LICENSE)

The 21 opening structures come from [Jake Schincariol’s YouTube Agent Skill](https://github.com/jakeschincariol/youtube-agent-skill) under its [MIT notice](skills/brief-to-cut/references/LICENSE-hooks.txt). Brief to Cut is an independent project unaffiliated with OpenAI or YouTube.
