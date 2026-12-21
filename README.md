# YouTube AI Agent

[راهنمای فارسی](README.fa.md) · [Creator playbook](skills/youtube-ai-agent/references/playbook.md) · [Example storyboard](skills/youtube-ai-agent/references/example.json) · [MIT](LICENSE)

Turn a question from your audience into an original video you can review locally. Write with ChatGPT or Codex, bring your own storyboard, or run the optional API pipeline. Supports English and Persian, vertical Shorts and landscape explainers.

**Try it without signing in.** Python 3.10+ and its standard library are enough to create the script, timed captions, metadata, scoring report and an offline review page. Rendering also needs FFmpeg.

~~~sh
git clone https://github.com/letmefind/youtube-ai-agent.git
cd youtube-ai-agent
python3 agent.py demo
~~~

Open `runs/demo/index.html`. The sample explains why fast Wi-Fi can still freeze a call. Every build uses a fresh directory so an edit cannot silently replace a reviewed cut.

## Make your first video

Install `ffmpeg` and `ffprobe` with libass, libx264 and AAC support. On Debian/Ubuntu, install `ffmpeg fonts-dejavu-core`. Check that `ffmpeg -filters` lists the `ass` filter. Use a font with Persian glyphs for Farsi.

~~~sh
python3 agent.py demo --render --out runs/first
python3 agent.py demo --lang fa --render --out runs/persian
~~~

Open the review page or play `video.mp4`. The demo uses silent animated graphics and burned-in captions. Each render includes a 1280×720 JPEG cover. The editor exports a separate SRT for adjustments. Scene times follow the audio when supplied. Timing within a scene is estimated.

## Work in ChatGPT or Codex

1. Run `python3 tools/package.py`. In ChatGPT on the web, choose **Plugins → Add ZIP file** if available and select `dist/youtube-ai-agent-plugin.zip`. Account and runtime support vary. See [OpenAI's plugin guide](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt).
2. Alternatively, copy the folder `skills/youtube-ai-agent` into your project's `.agents/skills/` for Codex. The skill includes its own Python entry point and references.
3. Try this request in the installed plugin or skill.

> Find recent questions about home Wi-Fi, propose three original tests, then write a 40-second Short about the most useful one. Show two scored openings and three title/cover pairs. Save an editable storyboard. Stop at review.

ChatGPT handles writing, planning, comment triage, channel audits and creative decisions. Local scripts handle scoring, edit suggestions, retention calculations and rendering. If your chat cannot run scripts, use this file-based path with ordinary ChatGPT.

~~~sh
python3 agent.py draft "Why does my call freeze?" --out runs/brief.md
~~~

Paste the generated brief into ChatGPT. Save just the returned JSON as `runs/plan.json`, then run

~~~sh
python3 agent.py build runs/plan.json --render --out runs/cut-1
~~~

Add `--lang fa` or `--format wide` to `draft`. Add `--notes voice.local.md` with your audience, phrases, facts, sources and topics to avoid. Only include material you can share with your chosen model.

## From brief to review in one command

**These commands can incur charges.** Start with a low provider spending limit. The CLI reads credentials from environment variables only. Never put them in the repository, a prompt, or an issue. Set only those required for the options you use.

| Operation | Configuration | Data sent |
| --- | --- | --- |
| `discover` or `produce --research` | `YOUTUBE_API_KEY` | Search query, region, language and time window to YouTube Data API v3 |
| `draft --ai` or `produce` | `OPENAI_API_KEY` | Topic, notes and optionally recent public titles to the Responses API |
| `illustrate` or `produce --images` | `OPENAI_API_KEY` | One visual prompt per scene to the image API |
| `--voice elevenlabs` | `ELEVENLABS_API_KEY` and `ELEVENLABS_VOICE_ID` | Each narration line to ElevenLabs using a voice you may use |
| Confirmed `upload` only | `YOUTUBE_OAUTH_TOKEN` | Reviewed MP4, metadata and audience settings to YouTube |

~~~sh
python3 agent.py discover "home Wi-Fi" --days 7 --region US
python3 agent.py produce "home Wi-Fi" --research --region US --images --voice elevenlabs --out runs/pilot
~~~

Open `runs/pilot/review/index.html`. The second command finds recent titles, asks for a distinct angle, validates the storyboard, rejects exact normalized title matches, generates stills and narration, and renders an MP4. It has no upload step. Review for originality, rights, accuracy, voice pronunciation and visual fit. Title comparison cannot detect all copying. Search results are ordered by views within a date window, without measuring growth velocity.

Omit `--research` to work from your own topic. Omit `--images` for geometric motion graphics. Omit `--voice` for silence. Use `--model` and `--image-model` to select compatible models available to your API project. The render is a motion-graphics or still-image sequence. It does not generate live-action footage.

### Control costs and edit individual shots

~~~sh
python3 agent.py draft "Latency under load" --ai --format wide --notes voice.local.md --out runs/wide.json
python3 agent.py illustrate runs/wide.json --assets runs/art
python3 agent.py build runs/wide.json --assets runs/art --voice files --render --out runs/wide
~~~

- Put approved `01.png`, `02.jpg`, etc. in the assets folder. Pictures are center-cropped. The illustration command skips existing numbered PNGs. Use a fresh folder for a different plan.
- For `--voice files`, supply one `01.wav`, `02.wav`, etc. per scene. Without recordings choose `--voice espeak` (requires `espeak-ng`) or `--voice say` (macOS, English Samantha). Use voices licensed for your intended distribution.
- `produce` saves `plan.json` before media generation. If a later stage fails, reuse that plan with `illustrate` or `build`. A retry of cloud narration can bill again.
- For scheduled drafts, run `produce` from your own scheduler with a unique dated `--out` path. For example, a daily shell task can pass `--out "runs/$(date +%F)"`. Configure its working directory and environment explicitly. This project installs no background jobs.

## Editorial tools

Run `python3 agent.py --help` or append `--help` to a subcommand.

~~~sh
python3 agent.py hooks "Why do calls freeze on fast Wi-Fi?" "چرا تماس تصویری گیر می‌کند؟"
python3 agent.py package "Why calls freeze on fast Wi-Fi" "Watch the delay"
python3 agent.py edit runs/demo/captions.srt
python3 agent.py chapters runs/demo/captions.srt
python3 agent.py retention runs/retention.csv --axis seconds --transcript runs/demo/captions.srt
python3 agent.py rank runs/observations.json
~~~

- Scores are heuristics, without validation as performance predictors. The language-aware scoring differs from the upstream tool. The [playbook](skills/youtube-ai-agent/references/playbook.md) covers all eleven editorial workflows.
- `edit` lists potential gaps, filler and retakes. Inspect the footage before cutting. `chapters` returns an empty list when three ten-second chapters cannot fit.
- Retention input is a two-column CSV such as `seconds,retained_percent` followed by `0,100` and `15,82` on separate lines. For percentage positions use `--axis percent --duration 600` with the actual duration. Use percentages like 82, not ratios like 0.82. The report shows observed drops in percentage points.
- `rank` accepts independent observations you have rights to analyze, as a JSON array of `{"channel":"A","title":"Test","views":1200}` objects. Use at least four comparable videos per channel. Match age and format. Keep this separate from YouTube API data. Zero medians and undersized groups are skipped.

## Upload only after review

Uploading is optional. You can always use YouTube Studio manually. Verify the destination account yourself. For API uploads use a short-lived access token authorized for [YouTube upload](https://developers.google.com/youtube/v3/guides/authentication) on that account. A search API key cannot upload.

~~~sh
python3 agent.py upload runs/first --privacy private --kids no --synthetic no
~~~

Choose the correct audience and [synthetic media disclosure](https://support.google.com/youtube/answer/14328491) for your video. This example only previews a private upload locally. Read the metadata, watch the full render, and check the chosen account. To submit, repeat the same command with `--approve REVIEW_ID` using the returned ID. Changing the video, metadata or settings invalidates it. The ID is a change check, not an authentication mechanism.

Only the video and metadata are sent. Set a custom thumbnail or separate caption track in Studio. The uploader suppresses subscriber notifications, defaults to private and never retries automatically. A lock blocks duplicate submissions from that directory. If a transfer fails, verify Studio before manually clearing `upload.lock`. Some [unverified API projects](https://developers.google.com/youtube/v3/docs/videos/insert) are restricted to private uploads.

## Privacy and development

This independent project uses YouTube API Services only for requested online actions. Review the [YouTube Terms](https://www.youtube.com/t/terms), [Google privacy policy](https://policies.google.com/privacy) and [API policies](https://developers.google.com/youtube/terms/developer-policies). Public discovery results go to standard output. Research mode forwards only titles from the results to OpenAI. Drafts, media and review files stay in the selected folders unless you share or upload them. Delete local outputs to remove them. Revoke Google authorization at [Google account permissions](https://myaccount.google.com/permissions). No project analytics or tracking.

~~~sh
python3 -m unittest discover -s tests -v
python3 tools/package.py
~~~

Tests use fixtures and simulated network responses. The render test runs when FFmpeg is installed. Contributions should include a reproducible test and omit keys, private footage and real audience exports.

## Credits

The 21 opening structures in [hooks.json](skills/youtube-ai-agent/references/hooks.json) come from [Jake Schincariol's YouTube Agent Skill](https://github.com/Jakeschincariol/youtube-agent-skill), used under its [MIT notice](skills/youtube-ai-agent/references/LICENSE-hooks.txt). The bilingual editor, production tools and review workflow are implemented here. This independent project is unaffiliated with YouTube, OpenAI and ElevenLabs.
