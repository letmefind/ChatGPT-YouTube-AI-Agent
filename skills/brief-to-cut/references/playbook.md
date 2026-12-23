# Editorial playbook

Use the relevant operation alone or combine them for an episode. Legacy names below
are request labels, not registered slash commands. Commands refer to `scripts/agent.py`.
Where Python is unavailable, give qualitative feedback and label scores unavailable.

## yt-viral · discovery

Use `discover TOPIC --lang CODE --days 7 --region US --limit 10` when the user has configured
the YouTube Data API. This returns recent search results ordered by views.
Use the [experiment procedure](experiments.md) for reference-driven work. Show up to five examples with source links, dates and one repeatable structure.
Offer three new ideas, each with a different example, audience or test.
Do not infer causation or trend velocity from a single snapshot.
For separately sourced comparable observations use `rank FILE`. Group similar age
and format first. Report channel median, multiple and sample gaps.

## yt-script · opening and narration

Read [hooks.json](hooks.json) for the 21 opening structures. Its examples are
illustrative, including any numbers. Write five openings using distinct structures.
Run `hooks LINE1 LINE2 LINE3 LINE4 LINE5` with each line as a separate literal argument.
Use `--lang CODE` for language-specific scoring. Show the strongest two, a weakness of each, and a reasoned pick. Keep word-count heuristics separate from creative assessment.
Preserve accuracy and natural phrasing even if the score falls. Confirm the title's
promise early. Show the demonstration, deliver the answer and end with one action.
Return timed beats with spoken copy and what appears on screen.

## yt-package · title and thumbnail

Generate ten distinct title / cover-copy pairs, run `package TITLE COPY` per pair with the target `--lang CODE`,
and return three options ranked by editorial judgment. The command checks wording only. Explain the tradeoff. Give framing, focal subject,
contrast and at most three cover words for the winner. Avoid repeating title words.

## yt-plan · capacity

Estimate actual hours available, existing material and desired cadence. Allocate one
main video, a low-effort follow-up and up to three clips that fit. Return a table with
day, working title, promise, reuse rights, effort and the first cut if time runs short.

## yt-edit · cut list

Run `edit TRANSCRIPT --lang CODE` on SRT or WebVTT. Check pauses against demonstrations, breaths
and B-roll. Return time ranges and reasons. A subtitle gap alone cannot prove silence.
Do not invent timestamps. The command proposes edits without altering the source.

## yt-shorts · clip candidates

Choose up to five self-contained spans, normally 20–55 seconds. Give exact start and end,
a new scored opening, a distinct two-second overlay, crop guidance and a loop or payoff.
Use only footage the creator may reuse. A clip list is a proposal until rendered.

## yt-chapters · navigation

Run `chapters TRANSCRIPT --lang CODE`. Retitle the draft headings in 3–5 useful words. Start at
00:00 and keep at least ten seconds per chapter, including the final one. If fewer
than three valid entries fit, explain why and omit the block.

## yt-seo · description

Write two lines answering the audience question. Include the creator's resources,
validated chapters when relevant, a short explanation, three target queries and
only relevant tags or alternate spellings. Do not promise rankings.

## yt-comment · reply queue

Count questions, corrections, praise and bait separately. Verify factual corrections,
draft short replies in the creator's voice, leave bait unanswered and recommend
one useful comment to pin. Surface repeated questions as future ideas.

## yt-retention · learning

Run `retention DATA.csv --axis seconds --transcript FILE.srt` or use
`--axis percent --duration SECONDS`. State the actual sampled interval and percentage
point change. Check the surrounding lines. Pick one edit to test and one outcome
to compare on the next similar video. Do not assume the edit caused a drop.

## yt-audit · channel review

Review the last ten available title / thumbnail pairs, first fifteen seconds of up to
three recent videos, cadence and supplied retention figures. Identify missing inputs.
Report one prioritized experiment, what to preserve and what can wait.
