# Production guide

[Brief to Cut](../README.md) · [Creator playbook](../skills/brief-to-cut/references/playbook.md) · [Language examples](languages.md)

[Choose a model](../skills/brief-to-cut/references/model-guide.md) or [import an existing MP4](../skills/brief-to-cut/references/channel.md#use-an-existing-mp4) without generating it again.

[Run a series and automate YouTube uploads](../skills/brief-to-cut/references/channel.md) with a private practice Short, independent build times and channel verification.

[Voice Studio](voice.md) covers the offline picker, cloud providers, reusable profiles, audio timing and music.

To work from an existing clip, [inspect it and run a visual experiment](experiment.md). The optional photo experiment needs extra packages.

[Director](../skills/brief-to-cut/references/direction.md) covers automatic and guided writing, the creative picker, full-screen clips, chart and map animation, subtitle options and the local score. For directed renders install Node.js 20+ and run `npm ci --prefix skills/brief-to-cut/scripts` from the repository root.

## Local setup

Run these commands in the repository with Python 3.10 or later. No Python dependencies are required. On Windows, substitute `py -3` for `python3`.

~~~sh
git clone https://github.com/letmefind/ChatGPT-YouTube-AI-Agent.git
cd ChatGPT-YouTube-AI-Agent
python3 agent.py demo
~~~

Open `runs/demo/index.html`. Select a shot to review its illustration, narration and visual notes. Each build uses a fresh directory to protect earlier cuts.

### Render the sample

For MP4 and cover export, install FFmpeg with `ffprobe`, libass, libx264 and AAC support. Check that `ffmpeg -filters` includes `ass`. On Debian or Ubuntu, install `ffmpeg` and `fonts-dejavu-core`. For Arabic and Persian, check that a font with the right glyphs is installed.

~~~sh
python3 agent.py demo --render --out runs/first
python3 agent.py demo --lang es --render --out runs/spanish
~~~

The sample includes five original illustrations. Open `index.html` in the output folder. Click a shot to play it. The MP4 has burned-in captions and silent audio by default. Rendering also produces a 1280×720 JPEG cover. The separate SRT stays editable. Scene durations follow the audio when supplied. Timing within each scene is estimated.

## ChatGPT and Codex

Use the [published plugin ZIP](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/brief-to-cut.zip), or build it with `python3 tools/package.py`. In ChatGPT on the web, choose **Plugins → Add ZIP file** if available and select `brief-to-cut.zip`. Account and runtime support vary. See [OpenAI's plugin guide](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt).

In Codex, copy the folder `skills/brief-to-cut` into `.agents/skills/` in your project and mention `$brief-to-cut`. The skill includes its own Python entry point and references. When working directly inside that folder use `python3 scripts/agent.py` in place of `python3 agent.py`.

Upgrading from v0.1.0? The skill ID changed from `youtube-ai-agent` to `brief-to-cut`. Install the new package and disable the older copy to avoid duplicate suggestions. Your existing plan files still work.

### Work without installing a plugin

Use the [copyable prompt](start.md), or generate a brief with an example for your target language.

~~~sh
python3 agent.py draft "Why does my call freeze?" --out runs/brief.md
~~~

Paste the generated brief into ChatGPT. Save just the returned JSON as `runs/plan.json`. To produce a local cut, run the following command.

~~~sh
python3 agent.py build runs/plan.json --assets runs/media --render --out runs/cut-1
~~~

Omit `--render` to review the plan with Python alone. Add `--lang fr` or `--format wide` to `draft` for French or landscape output. Use `--notes voice.local.md` for audience, phrasing, facts, sources and topics to avoid. Only include material you can share with your chosen model.

## Directed production

Set a [runtime](../skills/brief-to-cut/references/direction.md#requested-runtime), [match footage to the script](../skills/brief-to-cut/references/direction.md#choose-the-opening-and-the-footage) and [save an offline replay](../skills/brief-to-cut/references/direction.md#replay-a-saved-edit). The independent `source` command sends public search terms or page IDs to Wikimedia Commons. Downloading video requires `--take`. Review usage rights before use. Local catalog matching and replay have no online dependency.

## From brief to review in one command

**These commands can incur charges.** Start with a low provider spending limit. The one-off commands below use environment variables. The optional channel connector saves a Google refresh token in your home directory. Keep credentials out of the repository, prompts and issues. Configure only the services you use.

| Operation | Configuration | Data sent |
| --- | --- | --- |
| `discover` or `produce --research` | `YOUTUBE_API_KEY` | Search query, region, language and time window to YouTube Data API v3 |
| `draft --ai` or `produce` | `OPENAI_API_KEY` | Topic, notes, any selected reference and observations, and optionally recent public titles to the Responses API |
| `illustrate` or `produce --images` | `OPENAI_API_KEY` | One visual prompt per missing media scene to the image API |
| `--voice openai` | `OPENAI_API_KEY` | Preview text or scene narration, speaker, speed and directions to [OpenAI Realtime](voice.md#openai) |
| `--voice elevenlabs` | `ELEVENLABS_API_KEY` plus voice ID or filters | Filters for account voice queries, narration, speed, language and speaker for synthesis |
| `setup-vision` | Optional local setup | Requests classifier weights, class names and the example photograph from GitHub and Wikimedia |
| `setup-kokoro` | Optional local setup | Requests two model files from GitHub without sending narration |
| `channel tick` or `watch` with `--paid-draft` or `--paid-images` | `OPENAI_API_KEY` | Brief and notes for missing plans or visual prompts for missing illustrations to OpenAI |
| `channel tick` or `watch` with `--paid-voice openai` and matching profile | `OPENAI_API_KEY` | Scene narration and performance directions to [OpenAI Realtime](voice.md#openai) |
| `channel import` | Local FFmpeg and ffprobe | No network request. The copied MP4 waits for review. |
| `channel connect` and approved `--upload` | Desktop OAuth client and local refresh token | Consent, channel lookup and token refresh with Google. Approved MP4, metadata and schedule to YouTube |
| Confirmed one-off `upload` | `YOUTUBE_OAUTH_TOKEN` | Reviewed MP4, metadata and audience settings to YouTube |

~~~sh
python3 agent.py discover "home Wi-Fi" --days 7 --region US
python3 agent.py produce "home Wi-Fi" --research --region US --images --voice elevenlabs --out runs/pilot
~~~

Open `runs/pilot/review/index.html`. The second command finds recent titles, asks for a distinct angle, validates the storyboard, rejects exact normalized title matches, generates stills and narration, and renders an MP4. It has no upload step. Review for originality, rights, accuracy, voice pronunciation and visual fit. Title comparison cannot detect all copying. Search results are ordered by views within a date window, without measuring growth velocity.

Omit `--research` to work from your own topic. Use `--assets runs/media` for approved numbered media. Without files or generated illustrations the production command preserves the plan and identifies the need for media. Omit `--voice` for silence. Use `--preset auto`, `--preset quality`, `--preset balanced` or `--preset economy` (default) on `produce`. Override a choice with `--model` or `--image-model`. Run `python3 agent.py models` for the offline list. The render combines typography with motion graphics or still images.

### Control costs and edit individual shots

~~~sh
python3 agent.py draft "Latency under load" --ai --format wide --notes voice.local.md --out runs/wide.json
python3 agent.py illustrate runs/wide.json --assets runs/art
python3 agent.py build runs/wide.json --assets runs/art --voice files --render --out runs/wide
~~~

- Put approved `01.png`, `02.jpg`, etc. in the assets folder. Pictures are center-cropped. The illustration command skips existing numbered PNGs. Use a fresh folder for a different plan.
- For `--voice files`, supply one `01.wav`, `02.wav`, etc. per scene. Without recordings choose `--voice espeak` (requires `espeak-ng`) or `--voice say` (macOS, English Samantha). Use voices licensed for your intended distribution.
- `produce` saves `plan.json` before media generation. If a later stage fails, reuse that plan with `illustrate` or `build`. A retry of cloud narration can bill again.
- For a series, use the [channel planner](../skills/brief-to-cut/references/channel.md#3-choose-dates-and-times) and separate build and upload workers. The project installs no background jobs.

## Editorial tools

Run `python3 agent.py --help` or append `--help` to a subcommand.

~~~sh
python3 agent.py hooks "Why do calls freeze on fast Wi-Fi?" "Can a fast connection still lag?"
python3 agent.py hooks --lang es "¿Por qué se corta tu videollamada?"
python3 agent.py package "Why calls freeze on fast Wi-Fi" "Watch the delay"
python3 agent.py edit runs/demo/captions.srt
python3 agent.py chapters runs/demo/captions.srt
python3 agent.py retention runs/retention.csv --axis seconds --transcript runs/demo/captions.srt
python3 agent.py rank runs/observations.json
~~~

- Hook scores describe writing patterns. Title checks flag possible edits. Neither predicts performance. Keyword checks use the selected language. The 21 opening patterns are primarily English with additional Persian rules. Other languages only classify explicit questions. Score labels, diagnostics and CLI help are in English. The [playbook](../skills/brief-to-cut/references/playbook.md) covers all eleven editorial workflows.
- `edit` lists potential gaps, filler and retakes. Inspect the footage before cutting. `chapters` returns an empty list when three ten-second chapters cannot fit.
- Retention input is a two-column CSV such as `seconds,retained_percent` followed by `0,100` and `15,82` on separate lines. For percentage positions use `--axis percent --duration 600` with the actual duration. Express 82 percent as 82. The report shows observed drops in percentage points.
- `rank` accepts independent observations you have rights to analyze, as a JSON array of `{"channel":"A","title":"Test","views":1200}` objects. Use at least four comparable videos per channel. Match age and format. Keep this separate from YouTube API data. Zero medians and undersized groups are skipped.

## Upload only after review

**For automatic uploads**, follow the [channel connection and private rehearsal](../skills/brief-to-cut/references/channel.md#5-connect-your-youtube-channel). The channel worker uses browser consent, checks the channel ID and refreshes access for approved jobs. Stop the workers and run `python3 agent.py channel disconnect` to remove local access and pending approvals.

**For a one-off upload**, you can always use YouTube Studio manually. Verify the destination account yourself. For the standalone `upload` command use a short-lived access token authorized for [YouTube upload](https://developers.google.com/youtube/v3/guides/authentication) on that account. A search API key cannot upload.

~~~sh
python3 agent.py upload runs/first --privacy private --kids no --synthetic no
~~~

Choose the correct audience and [synthetic media disclosure](https://support.google.com/youtube/answer/14328491) for your video. This example only previews a private upload locally. Read the metadata, watch the full render, and check the chosen account. To submit, repeat the same command with `--approve REVIEW_ID` using the returned ID. Changing the video, metadata or settings invalidates it. The ID detects changes. OAuth authenticates the upload.

Only the video and metadata are sent. Set a custom thumbnail or separate caption track in Studio. The uploader suppresses subscriber notifications, defaults to private and never retries automatically. A lock blocks duplicate submissions from that directory. If a transfer fails, verify Studio before manually clearing `upload.lock`. Check [API access](https://developers.google.com/youtube/v3/docs/videos/insert) and confirm visibility in Studio.

## Privacy and development

This independent project uses YouTube API Services only for requested online actions. Review the [YouTube Terms](https://www.youtube.com/t/terms), [Google privacy policy](https://policies.google.com/privacy) and [API policies](https://developers.google.com/youtube/terms/developer-policies). Public discovery results go to standard output. Research mode saves the discovery records to discovery.json and forwards only the titles from those results to OpenAI. These are leads. Inspect footage separately before describing any demonstration. Local builds stay in the selected folders. The optional channel connector stores the refresh token and OAuth client in plaintext under `~/.brief-to-cut/youtube.json`, with local approval files under `~/.brief-to-cut/approved`. Keep that folder private. Cloud operations send the data shown in the table above. Delete local outputs to remove them. Revoke Google authorization at [Google account permissions](https://myaccount.google.com/permissions). No project analytics or tracking.

~~~sh
python3 -m unittest discover -s tests -v
python3 tools/package.py
~~~

Tests use fixtures and simulated network responses. Install `google-auth-oauthlib==1.6.0` to include the desktop login test. The render test runs when FFmpeg is installed. Contributions should include a reproducible test and omit keys, private footage and real audience exports.

## Credits

The 21 opening structures in [hooks.json](../skills/brief-to-cut/references/hooks.json) come from [Jake Schincariol's YouTube Agent Skill](https://github.com/Jakeschincariol/youtube-agent-skill), used under its [MIT notice](../skills/brief-to-cut/references/LICENSE-hooks.txt). The multilingual editor, production tools and review workflow are implemented here. This independent project is unaffiliated with YouTube, OpenAI and ElevenLabs.
