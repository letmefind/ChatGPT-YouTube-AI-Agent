# Narration commands

Run these commands from the skill folder. In a repository checkout replace `python3 scripts/agent.py` with `python3 agent.py` at its root. The [full guide](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/blob/main/docs/voice.md) includes setup, data flows and limitations.

## Pick and preview

~~~sh
python3 scripts/agent.py studio --out runs/voice-studio.html
python3 scripts/agent.py voices --voice kokoro --lang en
python3 scripts/agent.py preview --voice kokoro --accent british --gender male --music glow --out runs/listen
python3 scripts/agent.py demo --profile runs/listen/voice.json --render --out runs/narrated
~~~

`studio` uses embedded samples and works with Python alone. Actual synthesis needs FFmpeg plus an installed engine. For optional Kokoro setup, use Python 3.12 in a virtual environment, install `kokoro-onnx==0.5.0`, then run `python3 scripts/agent.py setup-kokoro`. The latter downloads about 354 MB from GitHub into `models/kokoro` under the working directory. `BTC_KOKORO_DIR` overrides this folder.

For custom text use `preview --text "..." --lang en` or `preview --plan FILE`. Preview reads up to 36 words from one input and exports up to 10 seconds. Save the private preview profile for the exact ElevenLabs voice ID. Keep profiles free of keys.

## Options

| Option | Use |
| --- | --- |
| `--voice kokoro` | English (American, British), Spanish, French, Brazilian Portuguese. Use `--speaker` or `--gender` and `--accent`. |
| `--voice espeak` | Installed eSpeak NG voices. Fast local drafts. |
| `--voice say` | Installed macOS voices. Test a short line first. |
| `--voice files --assets DIR` | Supply one WAV per scene starting at `01.wav`. |
| `--voice openai` | Paid. Requires `OPENAI_API_KEY`. Use a built-in speaker and optional accent, age, gender, style and emotion directions. |
| `--voice elevenlabs` | Paid. Requires `ELEVENLABS_API_KEY`. Use `ELEVENLABS_VOICE_ID`, `--speaker` or account filters. |
| `--speed 0.9` | Synthesis rate from 0.7 to 1.2. |
| `--music glow` | Original music with automatic ducking. Accepts a local MP3, WAV or `off`. Use `--music-db -17` to set the backing level. |

The [channel worker](model-guide.md#try-one-job-before-scaling) requires `--paid-voice openai` and a matching OpenAI profile to generate cloud narration. Use local narration or your own files for an offline queue.

For `openai`, install `python -m pip install "websockets>=14.2,<17"` in your environment. The engine uses `gpt-realtime-2.1-mini` with a fresh [Realtime session](https://developers.openai.com/api/docs/guides/realtime-conversations) per take. Try `marin` and `cedar`. Run `voices --voice openai` to see compatible speakers. Replace old `nova`, `onyx` or `fable` profiles. A missing transcript or changed words after normalization stops the job. Write out numbers, check names or supply a recording. Compare the entire audio with the script before approval. A transcript match cannot verify pronunciation.

Each paid preview sends a short excerpt. A paid render sends one request per scene. Repeat the engine flag explicitly with a cloud profile. Keep the synthetic voice disclosure in the description. Only use voices and tracks cleared for the intended distribution.
