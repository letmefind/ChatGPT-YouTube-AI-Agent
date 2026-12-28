# From an idea to a scheduled YouTube video

[Project home](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/) · [Download the offline planner](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/planner.html) · [Connect YouTube](#5-connect-your-youtube-channel) · [Stop or reschedule](#8-stop-reschedule-or-add-ideas)

**Automation Mode** runs on your computer. If ChatGPT already produced your videos, go from [setup](#1-install-the-local-tools) to [calendar](#3-choose-dates-and-times) to [import](#use-an-existing-mp4). You can skip the practice render and all AI generation. If you have an idea but no files yet, start with the private practice Short, then [choose a production model](model-guide.md).

| Step | Where it runs | When it happens |
| --- | --- | --- |
| Plan | Offline HTML page or local CLI | When you save a schedule |
| Build or import | Your computer | Render when due or import a finished file immediately |
| Review | You | Once per finished upload |
| Upload | Your computer with internet access | At or after each approved upload time |
| Go public | YouTube | At the accepted release time, subject to processing and channel restrictions |

The planner saves a file. The **worker** is the terminal command that reads the file and performs due work. You can close the planner. Keep the computer awake and the worker running for builds and uploads.

## 1. Install the local tools

Use the [source repository](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/) for the commands below. The plugin ZIP is for importing into ChatGPT. On a computer without Git, use **Code → Download ZIP** on GitHub, extract it, and open a terminal in the folder containing `agent.py`.

**Importing MP4s only?** You need Python, FFmpeg with ffprobe, the project files, time zone data and the optional Google login library from step 5. Skip Node.js, npm and step 2.

1. Install [Python](https://www.python.org/downloads/) (3.12 recommended), [Node.js](https://nodejs.org/en/download) (20 or later, with npm) and [FFmpeg](https://ffmpeg.org/download.html) with `ffprobe`, libass, libx264 and AAC. Put them on your PATH. [Rendering notes](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/blob/main/docs/guide.md#render-the-sample)
2. If using [Git](https://git-scm.com/downloads), get the project once.

~~~sh
git clone https://github.com/letmefind/ChatGPT-YouTube-AI-Agent.git
cd ChatGPT-YouTube-AI-Agent
~~~

3. Set up a Python environment. On macOS or Linux run the following.

~~~sh
python3.12 -m venv .venv
source .venv/bin/activate
~~~

On Windows use PowerShell.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
~~~

4. In that terminal, run the checks and install the renderer and time zone data. Skip both lines that start with `node` and `npm` if you only import MP4s. Reopen the project folder and repeat **just the activation line** in each new terminal.

~~~sh
python --version
node --version
ffmpeg -version
ffprobe -version
npm ci --prefix skills/brief-to-cut/scripts
python -m pip install tzdata
python agent.py channel --help
~~~

## 2. Try a private practice Short

**Optional English narration.** The next commands download a local speech engine and about 354 MB of model files. Listen to `runs/listen/preview.wav` before rendering. [More voices and accents](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/blob/main/docs/voice.md)

~~~sh
python -m pip install kokoro-onnx==0.5.0
python agent.py setup-kokoro
python agent.py preview --voice kokoro --speaker af_heart --speed 0.96 --music glow --out runs/listen
~~~

**Render the sample.** For a silent test, remove `--profile runs/listen/voice.json`. Use a fresh output directory for each practice run.

~~~sh
python agent.py channel demo --out runs/practice
python agent.py channel tick runs/practice --build --profile runs/listen/voice.json
python agent.py channel status runs/practice
~~~

Expect `ready for review` followed by `waiting for approval`. Open **`runs/practice/001-short-1/review/index.html`**. Play the MP4, read the captions, and check `metadata.json`. The sample uses a UTC clock, starts immediately and allows private upload from the next minute. It has **no public release time**.

To try a real private upload of this sample, skip to [Google setup](#5-connect-your-youtube-channel) and follow the practice commands in step 6. To use your own material first, continue below.

## 3. Choose dates and times

Download [planner.html](https://github.com/letmefind/ChatGPT-YouTube-AI-Agent/raw/refs/heads/downloads-v0.8.1/planner.html) and open the saved file in your browser. You can also generate a fresh copy with `python agent.py channel planner --out runs/planner.html`.

1. Choose **Use finished MP4s**, **Use my plans and media** or **Generate with API** in the workflow menu. Put one distinct idea on each line. For example, try “Why does my phone make the moon look tiny?” followed by “Why does a spinning wheel look stationary on camera?”
2. Select your first date, video language and time zone. Use a city such as `Europe/Stockholm` or `America/New_York`. Set **New cycle every** to `3` for one new topic every three days.
3. Edit each length in seconds. `480` makes eight minutes. Shorts use up to 180 seconds in this tool. Add or remove rows as needed.
4. Set a day offset and local clock separately for **Build**, **Private upload** and **Public release**. Day `0` is the first date. Day `1` is the next date. Select **Keep private** to omit a public release. For example, start building on day 0 at 22:00, upload on day 1 at 09:00 and go public on day 1 at 18:30. Leave time to watch the edit and for YouTube to process it.
5. Check the preview. Click **Save schedule.json** and move that file next to `agent.py`. **Copy ChatGPT brief** gives you a writing request you can use in chat.
6. Import the file into a fresh folder and inspect the expanded calendar.

~~~sh
python agent.py channel prepare runs/channel --from-file schedule.json
python agent.py channel plan runs/channel
~~~

The active file is now **`runs/channel/schedule.json`**. Only the calendar is saved. The model preset shown in the planner is a command option. Select it when you start the worker. The download is a separate copy. If the time is skipped or occurs twice during a daylight saving change, choose a different time and check again.

| Default slot | Length | Build | Private upload | Public release |
| --- | ---: | --- | --- | --- |
| `001-main` | 480 s | Day 0 · 08:00 | Day 0 · 16:00 | Day 0 · 19:00 |
| `001-short-1` | 35 s | Day 0 · 10:00 | Day 0 · 17:00 | Day 0 · 21:00 |
| `001-short-2` | 40 s | Day 1 · 08:00 | Day 1 · 12:00 | Day 1 · 18:00 |
| `001-short-3` | 45 s | Day 2 · 09:00 | Day 2 · 14:00 | Day 2 · 19:00 |

**Different frequencies.** Leave **Repeat every** blank to inherit the cycle. Set the episode to `7` days and a Short to `2` days to run them on independent calendars. Both still use each idea once, in order. With two ideas you get two of each selected slot. When the ideas run out, the worker finishes the queue.

<details>
<summary>Prefer a terminal instead of the planner?</summary>

Use these commands in place of importing the downloaded file. They start tomorrow in the selected zone with one idea, one wide video and three Shorts. The default CLI zone is UTC. Add `--start YYYY-MM-DD` with a real date to choose a start date.

~~~sh
python agent.py channel init "Why does the moon look tiny in photos?" --zone Europe/Stockholm --out runs/channel
python agent.py channel plan runs/channel
~~~

In the JSON file, `"upload": "1 14:30"` means 14:30 on the second day. A slot with `"publish": null` stays private. Use `"every_days": 7` inside a slot to override the global interval.

</details>

## 4. Build the videos

Each job has its own folder, for example `runs/channel/001-main/`. The default Shorts each tell a distinct story around the idea. They are separate edits, so a viewer can understand any one without watching the episode.

### Use an existing MP4

You can start with one complete episode and three finished Shorts. No new script, voice generation or rendering is required. Prepare the calendar first. Use the actual durations rounded to whole seconds and choose a future release time or **Keep private**. The build time still needs to precede the upload time but importing the file bypasses the build.

1. Put the files next to `agent.py` or use the actual paths in quotes. Choose **Use finished MP4s** in the planner to see the commands for your first idea. The following example uses four files. Replace the sample titles, descriptions and credits with your own. You can add `--tag "camera"` for each tag.
2. Run an import command for each selected slot **before** starting any build worker for this queue. For a second idea replace `001` with `002`.

~~~sh
python agent.py channel import runs/channel 001-main "episode.mp4" --title "The moon in your photos" --description "A comparison of two camera positions."
python agent.py channel import runs/channel 001-short-1 "short1.mp4" --title "The lighthouse test" --description "Watch the apparent size of the moon."
python agent.py channel import runs/channel 001-short-2 "short2.mp4" --title "Does zoom change perspective?" --description "Two shots from the same spot."
python agent.py channel import runs/channel 001-short-3 "short3.mp4" --title "Move before you zoom" --description "A framing experiment you can try."
python agent.py channel status runs/channel
~~~

3. Each command copies the original into a fresh `review/video.mp4`, checks decoding, orientation and duration, and stores the title and description in `review/metadata.json`. Open the MP4 directly. Expect `waiting for approval`. No YouTube or OpenAI connection is used here.
4. Check language, rights, captions, audio and disclosures manually. Continue to [Google setup](#5-connect-your-youtube-channel) and [approval](#6-review-and-approve-one-upload). Only run the upload worker for an import-only queue.

The importer accepts local MP4 files with one H.264 video track and one AAC audio track, landscape for wide and portrait for Shorts or vertical videos. Audio and video durations must agree within half a second. The video must match the scheduled whole seconds within half a second. The Short limit is 180 seconds. Import does not transcode, trim, repair or overwrite a cut. Allow space for a second copy. If the file changes after import, use a fresh slot and review again.

### Use ChatGPT and your own media

1. Put verified facts, HTTPS source links, pronunciation notes and creative preferences in each job’s `notes.md`. Run `python agent.py channel prepare runs/channel` again to refresh the prompts.
2. Open that job’s `prompt.md`, paste it into ChatGPT and request the completed JSON storyboard. Save the JSON alone as `plan.json` beside the prompt. Check the script against the sources. Have ChatGPT correct any inaccurate claims or awkward lines.
3. Put permitted media into the job’s `assets` folder. Use scene numbers including any intervening graphics. For a clip in scene one and a still in scene three, use `01.mp4` and `03.jpg`. Use the exact filename for a shot with an explicit `file` field. Supported stills include JPEG and PNG. Clips can be MP4, MOV or WebM. You can also add a reviewed [footage catalog](direction.md#choose-the-opening-and-the-footage) as `assets/catalog.json`.
4. Start the build worker. Use a local voice profile in the same language as the video, or omit `--profile runs/listen/voice.json` for a silent cut.

~~~sh
python agent.py channel watch runs/channel --build --profile runs/listen/voice.json
~~~

The worker checks for due jobs. It waits for a missing plan or an empty media folder. If only some required files are present, the job may pause with an error. To check one due job once, use `python agent.py channel tick runs/channel --job 001-main --build --profile runs/listen/voice.json`. Open each finished `review/index.html`. The report includes duration, decode checks and editorial notes.

### Optional automatic drafting and illustration

Use this route if you want the worker to write missing plans and make **generated still illustrations**. The worker does not source original footage, research claims or verify rights. Supply evidence in `notes.md` and review all generated material. Use actual footage for events, comparisons and experiments.

Choose a [model preset](model-guide.md#automation-mode-on-your-computer) first. `python agent.py models` works offline. `--preset auto` uses GPT-6.3 Astra with high effort for episodes and GPT-6.2 Sol with medium effort for Shorts. If illustrations are enabled, those formats use GPT Image 2.6 Sunburst and Flare respectively. The default without a preset is Economy. A preset alone cannot initiate any API call.

**These flags spend money.** Set `OPENAI_API_KEY` privately in your local environment. The draft request sends the brief and notes to OpenAI. Each missing media illustration sends its visual prompt. A default four-video cycle can require seven writing calls plus one image call per missing media scene. There is no built-in spending cap. Start with one due Short and an empty assets folder.

~~~sh
python agent.py channel tick runs/channel --build --job 001-short-1 --preset balanced --paid-draft --paid-images --profile runs/listen/voice.json
~~~

To apply those choices to every remaining job, run the following **instead of** the local build worker.

~~~sh
python agent.py channel watch runs/channel --build --preset auto --paid-draft --paid-images --profile runs/listen/voice.json
~~~

Use `--model` and `--image-model` for compatible models available to your API project. Omit `--paid-images` to use your own media. With only `--paid-draft`, the worker saves the new plan and waits for the first asset if the media folder is empty. Omit `--paid-draft` to supply your own plans. For [optional paid narration](model-guide.md#try-one-job-before-scaling), select `--paid-voice openai` and an OpenAI profile in the target language. Install `websockets` as described in the linked guide before enabling Realtime speech. A profile alone cannot enable cloud speech. You can also import the finished MP4 with its existing audio. A missed length target or missing asset can still require editing. See [recovery](#9-troubleshoot-a-job).

## 5. Connect your YouTube channel

Do this once per computer and channel. Use your own Google Cloud project. If you prefer to upload manually, open [YouTube Studio](https://studio.youtube.com/), choose **Create → Upload videos**, select the reviewed MP4 and use **Visibility → Schedule** or **Private**. You can skip the rest of the connection steps.

1. Sign in to [YouTube Studio](https://studio.youtube.com/) and confirm which channel you manage. In [Google Cloud Console](https://console.cloud.google.com/projectcreate), create or select a project.
2. Open the [YouTube Data API v3 library page](https://console.cloud.google.com/apis/library/youtube.googleapis.com) in that project. Select **Enable**.
3. In [Google Auth Platform](https://console.cloud.google.com/auth/branding), complete **Branding** with an app name, support email and contact email. Choose the appropriate **Audience**. For a personal external app in **Testing**, add the Google account that manages the channel under **Audience → Test users**.
4. In **Data Access → Add or remove scopes**, check the two permissions below. Save the changes. The worker asks Google to grant these permissions when you connect.
5. Under [Clients](https://console.cloud.google.com/auth/clients), choose **Create client → Desktop app**. Name it, create it and download the JSON. Store it **outside this checkout**. For the connection command below, save it as `youtube-desktop.json` in your Downloads folder.
6. In the activated project terminal, install the optional Google login library and connect.

| Permission | Why the worker asks |
| --- | --- |
| `https://www.googleapis.com/auth/youtube.upload` | Send the approved video and upload settings |
| `https://www.googleapis.com/auth/youtube.readonly` | Check the selected channel name and ID before sending |

~~~sh
python -m pip install google-auth-oauthlib==1.6.0
python agent.py channel connect --client ~/Downloads/youtube-desktop.json
~~~

On Windows, use `python agent.py channel connect --client "$HOME\Downloads\youtube-desktop.json"`. If the file has a different name, use its actual location.

7. Complete consent in the browser on the same computer. Choose the intended channel. Compare the returned **title and ID** with your [YouTube account settings](https://www.youtube.com/account_advanced). If they differ, run `python agent.py channel disconnect` and reconnect. A search API key alone cannot authorize an upload.

**Where access is stored.** The worker saves the channel, OAuth client details and refresh token in `~/.brief-to-cut/youtube.json`. This is a local plaintext file. Keep the whole directory private. Approvals live separately in `~/.brief-to-cut/approved/`. Never paste credentials into chat, upload them to GitHub or include them in a shared project. The worker refreshes access and checks the channel ID before sending a video.

**For recurring runs** Google issues refresh tokens that [expire after seven days](https://developers.google.com/identity/protocols/oauth2#expiration) for an external OAuth app in Testing with these scopes. Reconnect if access expires. For a lasting setup, check Google’s publishing and verification requirements for your project.

[Google’s consent setup](https://developers.google.com/workspace/guides/configure-oauth-consent) · [YouTube desktop client setup](https://developers.google.com/youtube/v3/quickstart/python) · [Installed app authorization](https://developers.google.com/youtube/v3/guides/auth/installed-apps)

## 6. Review and approve one upload

Watch the full MP4, verify usage rights and source credits, check the captions and confirm the audience and disclosure choices. The two switches below are **examples**. Choose `yes` or `no` for your own [made-for-kids setting](https://support.google.com/youtube/answer/9528076) and [altered or synthetic content disclosure](https://support.google.com/youtube/answer/14328491).

**Preview only.** For the practice Short, run this command.

~~~sh
python agent.py channel review runs/practice 001-short-1 --kids no --synthetic no
~~~

Check the file path, channel, title, description, tags, settings and `approval` code. For practice, verify `privacyStatus` is `private` and `publishAt` is absent. This step sends no video.

**Queue the exact cut.** If the preview is correct, replace `REVIEW_ID` with its approval code. Keep the same choices. An already-running upload worker can pick up a due job as soon as you approve it.

~~~sh
python agent.py channel review runs/practice 001-short-1 --kids no --synthetic no --approve REVIEW_ID
~~~

**Send a real private test.** Run this only if you want the file on the selected channel. It makes one pass and sends the approved video if the upload time has arrived. If you see `queued`, wait for the next minute and repeat the command.

~~~sh
python agent.py channel tick runs/practice --upload
~~~

Confirm **Private** in [Studio → Content](https://studio.youtube.com/). Find the link in `runs/practice/001-short-1/receipt.json`. You can delete the test video there in Studio.

**For your own series**, including imported MP4s, use the same preview and approval process with your queue and job ID. A scheduled submission contains `privacyStatus: private` and a future `publishAt` in UTC. The job summary also shows local times with offsets.

~~~sh
python agent.py channel review runs/channel 001-main --kids no --synthetic yes
python agent.py channel review runs/channel 001-main --kids no --synthetic yes --approve REVIEW_ID
~~~

Run the first line by itself. Use the second only after reviewing the preview. Repeat for `001-short-1`, `001-short-2` and `001-short-3`, choosing the correct settings and using each video’s own code. **An idea or a calendar never approves a video.**

## 7. Start automatic uploads

Open a second terminal in the project folder, activate the same environment and run the upload worker. A separate terminal lets uploads proceed while an episode renders. Start the worker only when you want approved uploads to go out.

~~~sh
python agent.py channel watch runs/channel --upload
~~~

It checks once a minute by default. Change this with `--seconds 30` (minimum 10). Add `--job 001-main` to restrict it to one job. To inspect the queue without sending anything, run `python agent.py channel status runs/channel` in another terminal.

- **Before upload time** an approved cut waits. If there is no approval, the worker keeps waiting.
- **When due** the worker verifies the approval, file, metadata, times and Google channel, then sends the MP4 and metadata privately with subscriber notifications disabled. Add a custom thumbnail or separate captions in Studio where available.
- **After acceptance** open `receipt.json` in the job folder and check Studio. If `check_studio` is true, the returned privacy or release time differed from the request. Verify the actual status immediately. A receipt records an API response. It cannot certify processing or public release.
- **While offline** no local work runs. After restarting, a late upload can proceed if the public time is still ahead or the cut stays private. A missed public time blocks submission until you reschedule and approve again.

The project installs no background service. For a dedicated host, you can have Task Scheduler or cron run `python agent.py channel tick runs/channel --upload` periodically. Use absolute paths to the project’s virtual environment and script, the same user account, and the checkout as the working directory. Avoid overlapping runs. Use a separate build task with the intended profile and flags if needed.

[Schedule a video in Studio](https://support.google.com/youtube/answer/1270709?hl=en) · [Upload API](https://developers.google.com/youtube/v3/docs/videos/insert) · [Publication time](https://developers.google.com/youtube/v3/docs/videos#status.publishAt)

## 8. Stop, reschedule or add ideas

| Goal | Action |
| --- | --- |
| Pause local work | Stop the watcher with **Ctrl+C**. Let active transfers finish when possible. Restart the same command to resume. |
| Cancel a pending approval | Run `python agent.py channel cancel runs/channel 001-main` before transfer begins. |
| Change an uploaded video | Use **YouTube Studio → Content → Visibility**. Local cancellation or shutdown has no effect on a video already sent. |
| Move a time | Stop the workers, edit `runs/channel/schedule.json` and run `channel plan`. Slot edits affect that slot across the queue. Review changed submissions again. |
| Continue the series | Append new questions to `ideas` in the active file. Keep existing ideas in order. Run the commands below, supply the new inputs and restart both workers. |
| Replace a topic, angle, language, format or duration | Prepare a fresh project folder and stop the old queue. Avoid approving a duplicate of an uploaded cut. |
| Disconnect | Stop the workers. Run `python agent.py channel disconnect` to remove the local Google session and all pending approvals for this user. Revoke access separately in [Google permissions](https://myaccount.google.com/permissions). |

~~~sh
python agent.py channel plan runs/channel
python agent.py channel prepare runs/channel
python agent.py channel status runs/channel
~~~

## 9. Troubleshoot a job

| Symptom | What to check |
| --- | --- |
| `planned` or `queued` | Compare the local time, date and zone with `channel plan`. A build or upload begins on the first eligible check. |
| `waiting for plan.json` or `waiting for media` | Check the job directory, scene numbers and filenames. Prompts are writing requests. The renderer needs a valid storyboard and the required media. |
| `build paused` | Stop the worker and read `attempt.json`. Fix the problem, save a backup of the marker outside the job, then move the marker out of the way. Retry only that job using `tick --build --job JOB_ID`. Reuse existing plans and images to avoid repeat charges. |
| Voice too long or short | Read the available time range in the error. Rewrite the affected lines or choose a suitable voice speed. The renderer refuses to cut speech or insert long gaps to hit a target. |
| `Approval stale` | Check the actual video, account, metadata, settings and calendar. Preview and approve the revised submission. |
| `publication time passed` | Choose a future public time or keep the upload private. Review again. |
| `upload locked`, timeout or lost connection | Check Studio for the existing video first. The uploader leaves `review/upload.lock` to prevent duplicate attempts. Only after confirming that no upload exists, stop the worker, archive the lock, cancel the pending approval and review again. |
| Sign-in fails or returns the wrong channel | Check the project, API, test user and Desktop client. Disconnect and reconnect with the intended channel. Reapprove pending videos. |
| API refusal or missing public schedule | Check the Google Cloud project’s access and quota, then the channel’s processing and visibility in Studio. If necessary, schedule the private video there. |
