---
name: autopilot-ops
description: How to operate and extend Video Autopilot from a chat session - running the pipeline on request ("run the pipeline"), checking on scheduled runs, the user's preferences, the environment, and hard-won lessons from building it. Read at the start of any session about this repo, before running or changing anything.
---

# Operating Video Autopilot

Read `CLAUDE.md` first. This file holds what a fresh session would otherwise have to rediscover.

## The owner
<!-- Filled in during setup from the owner's answers. Keep it short and update it when they tell you something new. -->
- Business: (name, what they do, where, who their customers are)
- On camera: (who appears, and how on-screen text and captions refer to them: usually "me"/"I" or "we", never their own name in the third person)
- Platforms: Instagram (auto-shared to Facebook), TikTok, YouTube Shorts, and YouTube long-form, unless they said otherwise.
- Never: (words, claims, topics, competitor names or styles they never want)
- They give feedback in each review folder's **Feedback** Google Doc and approve by moving the folder to `3-Approved`. Talk to them in plain language: no code, file paths or jargon unless they ask. Keep them posted during long waits.
- They read the summary emails. Every run that does something ends with one (Gmail connector, `notify_email` in `config.json`).

## "Run the pipeline"
1. `git fetch origin main && git merge --ff-only origin/main` (scheduled runs push learnings to `main`).
2. `python -m autopilot.cli status` and tell them what's waiting.
3. **Light work** (only approved videos to schedule, or one small revision): do it here, following `.claude/skills/edit-video/SKILL.md`, then update `LEARNINGS.md`, commit, and email the summary.
4. **Heavy work** (new raw videos, several revisions, library descriptions): fire the daily-run scheduled task with `fire_trigger` (id below), passing notes in `text`. Then wait in the background (`sleep` with `run_in_background`, 10–25 min) and check it with `list_events` (`kinds: ["result"]`) and `get_session`. A 4K edit takes about 5–15 min per video. When it finishes, sync, check its work (pushed code, revision counts, catalog), fix anything off, and report.
5. Code changes go through a PR on this business's own `video-autopilot` repo that you merge yourself (once the owner has said that's fine; it keeps `main` the source of truth for scheduled runs). Develop on the session's assigned branch, merge `main` into it before pushing, and never force-push.

## Scheduled tasks
| Name | Id | When (ET) | Does |
|---|---|---|---|
| Video Autopilot daily run | (id, filled in at setup) | 5:37 PM daily | everything in the runbook |
| Video Autopilot feedback check | (id, filled in at setup) | 7:55 PM daily | only applies Feedback docs |

Both fire fresh sessions with the Gmail connector and the repo attached. If you change how a run should behave, update their prompts with `update_trigger` (keep them self-contained).

## Environment (cloud)
- Secrets come from env vars and network secrets (see CLAUDE.md). `UPLOAD_POST_USER` must equal the Upload-Post **profile name**, (set during setup).
- The setup script is `setup.sh`. If it changes, the owner must paste it into the environment settings themselves. It installs ffmpeg, faster-whisper, `av<16` (PyAV 19 breaks faster-whisper), and its own `cffi`/`cryptography` (the system copies crash google-auth), all with `python3 -m pip`, plus HyperFrames 0.9.83 (`npm install -g`) and numpy for the youtube-edit skill.
- Node Playwright and Chromium are preinstalled; `autopilot/render_cards.js` uses them for graphics.

## Lessons (don't relearn these)
- **4K iPhone footage:** cut each segment in its own ffmpeg run, never with one trim-heavy filter graph, which runs out of memory.
- **Orientation:** some clips are tagged with the wrong rotation. Fix it per video with `{"rotate": 90|180|270}` (clockwise), which is saved in the folder's `style-override.json`.
- **Whisper word times** can be off by up to 0.8s at the edges. Cuts snap to pauses from Silero VAD (`edit.silences`) and to the quietest moment in a pause at retake joins (`edit.loudness`). Before a removed take, only trust a pause that starts within 0.15s of the word's end. VAD hears onsets late.
- **Retakes:** never cut them automatically (the old phrase-matching cut real lines). Read `python -m autopilot.retakes <work>` and write `cuts.json` per video. Keep the **last** take; keep lists, questions and emphasis said on purpose.
- **Verify cuts by re-transcribing the finished video** (`python -m autopilot.analyze <edited.mp4> <dir>` → `transcript.txt`). To find which side of a cut a stray word comes from, transcribe the raw audio either side of it.
- **Pacing:** owners often find automatic cuts too quick. Defaults keep pauses under 0.35s (ad) / 0.4s (organic), with `lead`/`tail` and `join_pause`. A video that needs tighter pacing is handled per video with `split_quiet`.
- **Per-video plans** live in the review folder: `overlays.json`, `cuts.json`, `words.json`, `parts.json` (clips joined in order) and `style-override.json`. `revise` reuses them. Don't bump revision counts while experimenting: reset `appProperties.revisions` if you re-render several times.
- **Long-form renders (2026-11-23):** HyperFrames is slow here (~3.7 s per second of HD, ~11 s per second of 4K, measured in 60 s chunks; extra workers don't help). YouTube videos run up to 15 minutes, HD unless they ask for 4K ("4K" in the file name, or in Feedback). `render-long.py` in the youtube-edit skill renders resumable 60 s chunks: run it in the background and, if it stops at the 2-hour command limit, run the same command again. A 15-minute HD video takes about 1.5 h end to end (≈1 h of render); 4K about 3.5–4 h (≈2 h 45 min of render). `apply-cut.py` cuts long/4K footage one segment per ffmpeg run (one big graph runs out of memory), and `post.py` streams the upload (multi-GB files).
- **Captions** sit below the face (`position_from_bottom` 0.22–0.30). Cards go below the captions, or above the head when they don't fit.
- **B-roll Library** (Drive → Video Autopilot → B-roll Library): never move anything out of it, only copy. 3–4 clips per tagged video, 2–4s each, mostly back to back (`"follows": true`). Descriptions and usage live in `broll_catalog.json`; keep its format (2-space indent, no trailing newline).
- **Doc text encoding (2026-11-23):** Drive reads a plain-text *update* of a Google Doc as Latin-1 whatever charset you send, so "50–70%" became "50â€“70%" in a caption and went out to Upload-Post that way. `drive.write_doc` now sends HTML with every non-ASCII character escaped, and `read_doc` repairs old garbled text. A scheduled post can be cancelled with `DELETE https://api.upload-post.com/api/uploadposts/schedule/<job_id>` and re-sent with `post.publish(..., when=...)` for the same slot; `GET .../schedule` lists what's queued.
- Caption docs often come back with extra blank lines. That isn't a real edit, so compare with whitespace collapsed before logging a caption change.

## Still open
- **YouTube long-form** (`.claude/skills/youtube-edit`, kit docs in `kit/`, licences in `LICENSES/`; tests: `cd .claude/skills/youtube-edit/scripts && python3 -m unittest tests`) runs the same 1-Raw → 4-Posted loop, posts to YouTube only (Caption line 1 = title), in its own schedule lane, at most one new long-form edit per run. Not built in: sound effects/music (no files), stock/AI B-roll.
- Instagram/TikTok might show only the hook line (Upload-Post `title`) instead of the full caption. Check the Upload-Post dashboard if the owner mentions short captions.
- `auto_post` is off. Suggest turning it on for a style once 9 of its last 10 videos are approved with no changes.
