![Brief to Cut — A ChatGPT skill for YouTube creators. A lighthouse stands against a rising moon.](docs/header.png)

**Brief to Cut is a ChatGPT skill for YouTube creators.** Turn a viewer’s question into an original script, a shot list and a captioned video you can review before publishing. Works with Codex, too.

**[Download the plugin](https://github.com/letmefind/youtube-ai-agent/releases/download/v0.2.0/brief-to-cut.zip)** &nbsp; · &nbsp; [Try the prompt in ChatGPT](docs/start.md) &nbsp; · &nbsp; [Download the 31-second demo](https://github.com/letmefind/youtube-ai-agent/releases/download/v0.2.0/brief-to-cut-demo.mp4)

## Start with one question

> Why does the moon look so small in photos? Turn this into a 30-second YouTube Short for beginners. Give me two openings and five shots. Show what changes when I step back and zoom in.

[![Three frames from the demo. From farther away, the moon appears much larger beside the same lighthouse.](docs/short.jpg)](https://github.com/letmefind/youtube-ai-agent/releases/download/v0.2.0/brief-to-cut-demo.mp4)

The [sample storyboard](skills/brief-to-cut/references/example.json) pairs every spoken line with a visual direction. [Download the sample project](https://github.com/letmefind/youtube-ai-agent/releases/download/v0.2.0/brief-to-cut-review.zip), unzip it and open `index.html`. Select a shot to play it, then download the script, captions or cover. The demo is silent and works offline.

## Use it in ChatGPT

1. Download [brief-to-cut.zip](https://github.com/letmefind/youtube-ai-agent/releases/download/v0.2.0/brief-to-cut.zip). Keep it zipped.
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
git clone https://github.com/letmefind/youtube-ai-agent.git
cd youtube-ai-agent
python3 agent.py demo
~~~

Open `runs/demo/index.html`. With [FFmpeg installed](docs/guide.md#render-the-sample), create a vertical MP4 or try a second language.

~~~sh
python3 agent.py demo --render --out runs/first
python3 agent.py demo --lang es --render --out runs/spanish
~~~

## Languages

English is the default. Choose a language for the script, captions, metadata and review page. Arabic and Persian use a right-to-left layout.

[English](docs/languages.md#english) · [Español](docs/languages.md#español) · [Français](docs/languages.md#français) · [Deutsch](docs/languages.md#deutsch) · [Português do Brasil](docs/languages.md#português-do-brasil) · [Svenska](docs/languages.md#svenska) · [العربية](docs/languages.md#العربية) · [فارسی](README.fa.md)

## Before publishing

The local demo stays on your device. Optional research, AI images and speech use external services and may cost money. A build stops at review. YouTube upload requires a separate command and approval for that cut.

[Production guide](docs/guide.md) · [Data and costs](docs/guide.md#from-brief-to-review-in-one-command) · [Upload controls](docs/guide.md#upload-only-after-review) · [Contributing](docs/guide.md#privacy-and-development) · [MIT license](LICENSE)

The 21 opening structures come from [Jake Schincariol’s YouTube Agent Skill](https://github.com/jakeschincariol/youtube-agent-skill) under its [MIT notice](skills/brief-to-cut/references/LICENSE-hooks.txt). Brief to Cut is an independent project unaffiliated with OpenAI or YouTube.
