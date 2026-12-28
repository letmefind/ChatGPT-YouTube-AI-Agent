# Which model should I choose?

[Project home](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/) · [Channel planner](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/planner.html) · [Automation setup](channel.md)

**Checked December 28, 2026.** These are editorial starting points based on the published capabilities of the models. We have not run a blinded video comparison or measured viewer retention. The model picker can vary by plan and workspace. Check the linked sources before a large run.

## Simple Mode in ChatGPT

Select your model in the ChatGPT composer. If the default slider hides an option, open the model name to see available levels. The plugin cannot change this selection.

| Task | Try first | What to check |
| --- | --- | --- |
| Brainstorm five hooks | GPT-6.3 Astra · Light | Can you actually film the promised reveal? |
| Plan a documentary and three Shorts | GPT-6.3 Astra · Medium | Does each shot reveal something the narration alone cannot? |
| Get a second treatment of the same brief | GPT-6.2 Sol · High | Compare the opening with identical sources, footage and voice. |
| Review a difficult outline or contradictory sources | GPT-6.3 Astra · Pro, where available | Check each claim and its source. Use the extra effort on the disputed sections. |

Light and Medium are reasoning levels. A higher level can give the model more time to plan. It does not supply missing footage, improve a low-resolution source, or add a new animation engine.

**Try a 30-second test before producing eight minutes.** Paste the request below with your own topic and material.

> Make two openings for “How does a VPN work?” in Persian. Use the same evidence, narration style, length and permitted assets. In take A, follow one request from a phone to the destination. In take B, start with the result of a controlled comparison, then explain it. Animate the connections as the narrator names them. Keep labels readable on a phone. Mark illustrations clearly. Use a real recording for claims about observed results, or flag it as missing. Check pronunciation and subtitle timing. If rendering is available, export the two 30-second samples. Stop before any upload or paid API call.

Compare the first five seconds with sound off, the explanation with sound on, and the final reveal. Remove any shot that only restates the subtitle. For a meaningful model comparison, reuse **the same opening, source material and prompt** with each model. Vary only the model or reasoning level. Pick the strongest version before producing the remaining chapters.

If chat delivered a complete MP4, keep it. Use [import](channel.md#use-an-existing-mp4) for a scheduled upload. If chat delivered a plan, use the [local build workflow](channel.md#use-chatgpt-and-your-own-media).

## Automation Mode on your computer

You can import finished videos or render prepared plans with **zero generation API calls**. The presets below apply when you explicitly make paid requests. Run `python agent.py models` to see the list offline. The list does not query your account or test access.

| Preset | Writing model | Reasoning | Illustration model | Quality |
| --- | --- | --- | --- | --- |
| `economy` | `gpt-6.1-terra` | medium | `gpt-image-2.6-flare` | low |
| `balanced` | `gpt-6.2-sol` | medium | `gpt-image-2.6-flare` | medium |
| `quality` | `gpt-6.3-astra` | high | `gpt-image-2.6-sunburst` | high |
| `auto` | Astra for episodes, Sol for Shorts | high / medium | Sunburst for episodes, Flare for Shorts | high / medium |

With `--preset auto`, a wide or vertical episode uses **both** Quality choices. A Short uses **both** Balanced choices. The selection follows the format field, even when two videos have the same length. The command-line default is `economy`. Choose `quality` explicitly to use it for all four videos. Use `--preset` on `channel tick`, `channel watch`, `produce`, `draft --ai` or `illustrate`. The planner previews these settings and displays the flag to use. It never writes spending permission into a schedule.

### Choose what to pay for

| Resource | Local route | Optional paid route |
| --- | --- | --- |
| Script | Supply `plan.json` from chat | `--paid-draft` sends the topic and notes to the Responses API when the plan is missing. |
| Footage and illustrations | Supply permitted clips or a local catalog | `--paid-images` generates missing stills from the shot descriptions. The renderer animates and edits them. |
| Narration | Your recordings or [a compatible local voice](voice.md) | `--paid-voice openai` plus a matching profile sends each narration line to `gpt-realtime-2.1-mini`. Try `marin` and `cedar`. |
| Upload | Use Studio yourself or approve a queued video | No OpenAI generation request is required for YouTube submission. |

For a documentary, reserve generated stills for illustration. Match source footage, screen recordings, maps or charts to claims. A still of a server cannot show how a connection changes. Keep local footage and the queue's automatic illustration pass separate.

**Budget example.** With missing scripts, the default eight-minute video takes four writing calls, one per two-minute section. The 35, 40 and 45 second Shorts require one each. That totals seven writing calls per idea. If the resulting plans contain 60 unfilled media shots and 95 narrated scenes, enabling both image generation and cloud narration would add up to 60 image requests and 95 speech requests for that run. Existing plans and numbered PNGs can reduce generation. Retrying work may cost more. The worker has no spending cap. API usage is billed separately from a ChatGPT subscription.

### Try one job before scaling

First [prepare a schedule and a voice profile](channel.md#3-choose-dates-and-times). Keep `OPENAI_API_KEY` in your local environment. These commands start **billable work** for due jobs. Choose the one that matches your inputs.

**One Short with your own footage and local voice.** If the folder is empty, the draft is saved and the worker waits for the required media.

~~~sh
python agent.py channel tick runs/channel --build --job 001-short-1 --preset balanced --paid-draft --profile runs/listen/voice.json
~~~

**A series with generated illustrations and a local voice.** Start this only when you want every due job in the queue processed.

~~~sh
python agent.py channel watch runs/channel --build --preset auto --paid-draft --paid-images --profile runs/listen/voice.json
~~~

**Optional cloud setup.** Install the voice client once inside your Python environment. Realtime uses one WebSocket session per take. See the [voice guide](voice.md) for transcript checks and profile compatibility.

~~~sh
python -m pip install "websockets>=14.2,<17"
~~~

**Optional paid Persian narration.** Set the schedule language to Persian (`fa`). Listen to this short paid preview first. The same setup works in English with `--lang en` and English text. Test names, numbers and pauses in the language you will use.

~~~sh
python agent.py preview --voice openai --speaker marin --lang fa --style documentary --text "وقتی این دکمه را می‌زنی، مسیر اتصال چه تغییری می‌کند؟" --out runs/voice-fa
~~~

For one **prepared** Persian job with a local plan and assets, use the profile explicitly. This command can pay for speech only. Change the job ID if needed.

~~~sh
python agent.py channel tick runs/channel --build --job 001-short-1 --paid-voice openai --profile runs/voice-fa/voice.json
~~~

The OpenAI voice profile must match the episode language. The queue also supports local voices. ElevenLabs remains available for one-off previews and renders. Always disclose synthetic narration appropriately. After each render, review the actual MP4 and inspect `review/report.json`, including the shot types, longest span without footage, frame checks and warnings. Review imported MP4s directly.

### Override a preset

Use `--model` for the text model and `--image-model` for the image model. In `illustrate`, `--model` selects the image model. An explicit model ID clears the corresponding preset effort or quality so a custom model receives only settings you request. Use `--effort` or `--image-quality` to set it again. The controls accept `low`, `medium`, `high`, `xhigh` or `max`. Verify support for custom models before use. Model errors stop the job. The worker does not switch to a different paid provider.

The old default `gpt-5-mini` was retired on December 11, 2026. Remove explicit references from old tasks or replace them with a supported model. Upgrade both the local checkout and any imported ZIP you use. Your existing videos can still be imported.

## Sources

- [ChatGPT model picker](https://help.openai.com/en/articles/20001354-choosing-a-model-in-chatgpt) and [plan-specific reasoning levels](https://help.openai.com/en/articles/20001733-bringing-chat-and-work-together-in-chatgpt)
- [OpenAI API models](https://developers.openai.com/api/docs/models), [reasoning controls](https://developers.openai.com/api/docs/guides/reasoning), [pricing](https://developers.openai.com/api/docs/pricing) and [retired models](https://developers.openai.com/api/docs/deprecations)
- [Image API parameters](https://developers.openai.com/api/reference/resources/images/methods/generate), [Sunburst](https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst), [Flare](https://developers.openai.com/api/docs/models/gpt-image-2.6-flare) and [Realtime voices](https://developers.openai.com/api/docs/guides/realtime-conversations) and [GPT-Realtime-2.1 mini](https://developers.openai.com/api/docs/models/gpt-realtime-2.1-mini)
- [ChatGPT Plus and separate API billing](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus)
