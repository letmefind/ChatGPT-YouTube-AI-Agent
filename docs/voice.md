# Voice Studio

[Brief to Cut](../README.md) · [Download the voice picker](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/voice-studio.html) · [American English demo](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-demo.mp4) · [British English demo](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-uk.mp4) · [Spanish demo](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/releases/download/v0.3.0/brief-to-cut-es.mp4)

Start with the same line in several voices. Listen to the pauses and the pronunciation of the key words. Then try the first two shots of your own script before committing to a full video.

## Listen without installing anything

1. Download `voice-studio.html` and open the saved file in a browser. The nine AI voice samples and the original **Glow** instrumental are embedded. The picker makes no API calls.
2. Select **Kokoro**, a language and a voice. Compare American and British English, or listen to Spanish, French and Brazilian Portuguese. Adjust the speech rate and music level. The browser mix approximates the result.
3. Choose **Save voice profile**. Keep the downloaded `voice.json` next to `agent.py` in your checkout or attach it to a chat with the skill enabled. A profile stores settings. Generating new speech requires an engine.

You can also create the same picker with `python3 agent.py studio`. Open `runs/voice-studio.html`. No account or audio tools are needed for this step.

## Local neural speech

Install [FFmpeg with libass](guide.md#render-the-sample). From the repository root, set up a Python environment once. These examples use Python 3.12 on macOS or Linux.

~~~sh
python3.12 -m venv .venv
source .venv/bin/activate
python3 -m pip install kokoro-onnx==0.5.0
python3 agent.py setup-kokoro
~~~

On Windows, create the environment with `py -3.12 -m venv .venv`, activate `.venv\Scripts\Activate.ps1` in PowerShell, and use `python` in place of `python3`.

The setup command downloads approximately 354 MB from the [kokoro-onnx release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) and checks both files against [the pinned checksums](../skills/brief-to-cut/scripts/studio/models.py). For manual setup, put `kokoro-v1.0.onnx` and `voices-v1.0.bin` in `models/kokoro/` and rerun the command to verify. Set `BTC_KOKORO_DIR` for another directory. Your script stays local with this engine.

### Make a narrated Short

~~~sh
python3 agent.py preview --voice kokoro --accent american --gender female --speed 0.90 --music glow --out runs/listen
python3 agent.py demo --profile runs/listen/voice.json --render --out runs/narrated
~~~

Play `runs/listen/preview.wav` before rendering. To use the picker settings instead, pass `--profile voice.json`. Open `runs/narrated/index.html` or play `video.mp4`. Choose a new output directory for each take.

### Use your own script

~~~sh
python3 agent.py voices --voice kokoro --lang en --accent british
python3 agent.py preview --plan runs/plan.json --voice kokoro --speaker bm_george --out runs/try-george
python3 agent.py build runs/plan.json --profile runs/try-george/voice.json --music glow --render --out runs/final
~~~

Use `--text "A short line to test"` instead of `--plan` for a custom preview. A preview synthesizes up to 36 words from your text or the opening two scenes in a single request. It exports up to ten seconds, favoring a pause near the end. An entire render synthesizes each scene separately, so delivery can vary slightly.

## Choose a voice engine

| Engine | Controls | Best use |
| --- | --- | --- |
| `kokoro` | Speaker, accent, gender, speed | Local narration in English, Spanish, French and Brazilian Portuguese |
| `espeak` | Installed language, available regional voice, gender variant, speed | Lightweight rough cuts with `espeak-ng` installed |
| `say` | Installed macOS speaker, locale, speed | Local tests on a Mac with functioning system speech |
| `files` | Numbered WAV files supplied by the creator | An existing recording, in any supported storyboard language |
| `openai` | Built-in voice, speed and instructions for accent, age, gender, delivery and emotion | Expressive direction using a paid speech API |
| `elevenlabs` | Voice ID, account filters and speed | A consistent account voice with character timing when available |

The script and voice profile must share a language. `--lang` chooses the language for `demo`, `preview` and `produce`. A saved storyboard already specifies its language. Translate its spoken copy, headings and metadata before using another language. Language, accent and voice availability depend on the engine. A silent cut remains the default when you omit voice and music.

### OpenAI

The optional OpenAI voice engine uses [GPT-Realtime-2.1 mini](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini) over a [WebSocket](https://developers.openai.com/api/docs/guides/realtime-websocket). Install the voice client in your active Python environment. You can list the built-in voices without connecting.

~~~sh
python3 -m pip install "websockets>=14.2,<17"
python3 agent.py voices --voice openai
~~~

Set `OPENAI_API_KEY` privately. The following preview and render **incur API charges**. Each take sends its text, speaker, speed and delivery instructions in a separate session. Compare `marin` and `cedar` before committing to a long script. Age, emotion and accent are directions and can vary.

~~~sh
python3 agent.py preview --voice openai --speaker cedar --accent british --age middle_aged --style documentary --emotion curious --speed 0.95 --music glow --out runs/narrator
python3 agent.py demo --render --voice openai --profile runs/narrator/voice.json --out runs/documentary
~~~

Delivery choices are `natural`, `documentary`, `educational`, `cinematic`, `shorts` and `news`. Emotions are `neutral`, `warm`, `curious`, `calm`, `excited`, `serious` and `playful`. Speech speed ranges from 0.70 to 1.20 across engines.

**Check the read.** The worker waits for completed audio and compares the service transcript to the script using normalized words. Missing or changed words stop that build without an automatic retry. Write numbers as spoken words and review acronyms if a line fails. The check ignores differences such as capitalization and most punctuation. It cannot catch every mispronunciation or verify the actual recording. Listen to the full audio alongside the script before approval. A new render can bill previously generated takes again.

**Upgrading from 0.8.0 or earlier?** The [Speech API models retire on January 6, 2027](https://developers.openai.com/api/docs/deprecations). Recreate profiles using `fable`, `nova` or `onyx` with a supported speaker. Check [Realtime pricing](https://developers.openai.com/api/docs/pricing) and [API data controls](https://developers.openai.com/api/docs/guides/your-data) before sending scripts.

### ElevenLabs

Set `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` for a voice you may use. Alternatively, supply `--speaker` directly or search your account by label. The [voice query](https://elevenlabs.io/docs/api-reference/voices/search) sends the filters and reads up to 100 matches. The selected voice determines the accent. Check the sample in your intended language.

~~~sh
python3 agent.py voices --voice elevenlabs --accent american --gender female
python3 agent.py preview --voice elevenlabs --accent american --gender female --speed 0.98 --out runs/eleven
python3 agent.py demo --voice elevenlabs --profile runs/eleven/voice.json --render --out runs/episode
~~~

Filters select the first matching account voice. A specified speaker must match the filters. An unfiltered request uses the explicit speaker or the environment ID. The private preview profile pins the chosen ID. The shareable review omits it. Keep private profiles out of Git. [Speech with timestamps](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps) transmits narration, language, speed and the voice ID and can incur charges.

For individual renders, each cloud engine requires the matching explicit `--voice` flag even with a profile. In the [scheduled queue](../skills/brief-to-cut/references/model-guide.md#try-one-job-before-scaling), cloud narration requires `--paid-voice openai` and a matching OpenAI profile. ElevenLabs is available for individual renders. Every new cloud preview or render can be billed. No key belongs in a profile, script, chat or issue.

## Music and timing

- Add `--music glow` for the included instrumental, `--music path/to/track.mp3` for a permitted MP3 or WAV, or `--music off` for voice only. Custom music stays local. Pass the file again on later runs so its private path never travels in a shared profile.
- The mixer loops and fades the music, lowers it under speech and targets −16 LUFS integrated with a −1.8 dBTP ceiling before AAC encoding. `--music-db -17` is the default trim with speech. Adjust between −32 and −8 dB. The result depends on the source and duration.
- Review `narration.wav` separately from the mixed video. It contains the aligned 48 kHz mono voice track without music, with light filtering and level correction. For your own recordings, use `--voice files --assets runs/media` with `01.wav`, `02.wav` and so on.
- Scene length follows the recording. The caption clock uses validated character timing from ElevenLabs where available, or estimates phrase boundaries from word lengths and nearby pauses. Check `report.json` for `provider`, `audio-estimate` or `text-estimate` per scene. The editable SRT and burned-in captions use the same timeline.
- Keep the synthetic narration disclosure with AI-voiced videos. Check your rights to any external music and voices. A preview or render does not publish to YouTube.

## Troubleshooting

If a system voice returns silence, try a different installed speaker or Kokoro. Where a chat cannot run FFmpeg or access model files, export the storyboard and profile and run the local commands. For long virtual environment paths, use a short writable temporary directory. Reopen the virtual environment before subsequent sessions.

The [Kokoro model](https://huggingface.co/hexgrad/Kokoro-82M) and runtime are installed separately. The included sample recordings were synthesized from the project's original photography script. The original Glow instrumental is distributed with this project.
