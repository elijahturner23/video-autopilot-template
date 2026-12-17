---
name: edit-video
description: Run the video pipeline. Edit new raw videos from Drive, put them up for review, apply review feedback, and post approved videos to Instagram (auto-shared to Facebook), TikTok and YouTube Shorts, and long-form videos (YouTube editing style) to YouTube. Use for the scheduled run ("run the video pipeline") or when the user asks to edit, revise or post a video.
---

# Video pipeline run

Run from the repo root. Every `autopilot.cli` command prints JSON.

There are three editing styles, each with its own Drive folders (Video Autopilot → Ad editing style /
Organic editing style / YouTube editing style → 1-Raw, 2-Review, 3-Approved, 4-Posted) and its own files in the repo:
`styles/<style>/style.json`, `styles/<style>/STYLE.md` and `styles/<style>/LEARNINGS.md`. Every item
`status` returns has a `style` (`ad` or `organic`). For each video, read that style's STYLE.md
and LEARNINGS.md first, follow its "Rules learned", and avoid anything its feedback log shows the
user has rejected before. The commands pick the style from the folder the video is in, so you
never pass it. "STYLE.md", "LEARNINGS.md" and "style.json" below mean the video's own style's files.

## 1. See what's waiting
Each style must be learned from the owner's own examples first. If a raw video sits in a style whose
`style.json` still has `"learned": false`, don't edit it: leave it in 1-Raw and say in the summary email
that they need to add 3–5 example videos to that style's Examples folder (then run study-examples).

`python -m autopilot.cli status`. If raw, review-with-feedback and approved are all empty, stop and say "nothing to do".

## 2. New raw videos (`raw`)
**YouTube style (`"longform": true`) is different:** it is a long 16:9 video for YouTube only, edited
with the youtube-edit skill. Follow "The Drive pipeline" in `.claude/skills/youtube-edit/SKILL.md`
instead of the steps below (they share `edit-raw`, `to-review`, the Feedback doc and B-roll rules).
Edit at most one new YouTube video per run; the rest wait for the next run (say so in the email).
YouTube videos run up to 15 minutes and render in HD unless the item's `resolution` is `4k` ("4K" in its
name) or its Feedback asks for 4K. The render takes hours (about 1.5 h end to end for 15 minutes of HD,
3.5–4 h in 4K), so do everything else in the run first (Reels edits, revisions, scheduling) and the
YouTube edit last; send the summary email for the rest before the long render starts, then a second
email when the YouTube video is in review.

Each item in `raw` is either a `video` (just the footage) or a `folder` holding the footage plus
the b-roll and screenshots the user wants in that video (`assets`). For each one:
1. `python -m autopilot.cli edit-raw <id>`. This returns `work`, `transcript`, length, cut count
   and `assets` (local paths; `broll` = video, `proof` = image).
2. Cut the retakes (every video; the user flubs lines and says them again). Run
   `python -m autopilot.retakes <work>` to see the numbered transcript (`12:word`, a new line at each
   pause; `12~word` marks words a simple check thinks are an earlier take: a hint, often wrong).
   Read it like an editor and write `<work>/cuts.json` with `{"drop": [[from, to], ...]}`
   (word numbers, inclusive):
   - When a line is started again, keep the **last** take and drop the earlier ones, plus any
     stumble or half-word between them (e.g. "I started out. I started out as an entrepreneur" →
     drop the first "I started out").
   - Drop abandoned fragments that go nowhere ("He knew that he was gonna venture", "I will say").
   - Never drop lines said on purpose, even if they repeat words: lists ("you need more visibility,
     you need more business, you need more leads"), questions ("How are you marketing yourself?
     How are you different...?") and emphasis ("very very convenient").
   - Make sure what's left reads as clean sentences, with no doubled words ("and and") at the joins.
   Write `{"drop": []}` if there's nothing to cut. Then the graphics:
   Plan the graphics: write `<work>/overlays.json` (format and examples are in the docstring of
   `autopilot/overlays.py`), then run `edit-raw <id>` again to render both. It reuses the transcript.
   Pin each overlay to a phrase from `<work>/timeline.json` (the edited timeline). Follow the
   "Graphics" rules in STYLE.md:
   - **heading** (every video, both styles): a written title above the speaker's head saying what
     the video is about, up for the whole video. Keep it short (3–8 words) and in the video's own
     words, e.g. "3 things to get clients on Instagram". Use `"background": "white"` (black letters)
     or `"black"` (white letters), whichever stands out more against that footage.
   - **icons**: 1–4 icons when the speaker lists things or names a concept. Find icon names with
     `python -m autopilot.overlays icons <word> [<word>...]`.
   - **checklist**: for steps, requirements or "what you get", with each item ticking as it's said.
   - **stat**: a big number, only for numbers actually said.
   - **pills**, **chip**, **bars**, **steps** and **zoom** (from the YouTube editor skill, adapted
     for 9:16): follow "Motion, zooms and graphics" in STYLE.md to pick the card that fits what is
     said, never the same kind twice in a row and one card at a time (`edit-raw` prints a WARN for
     either: fix it). Cards animate by themselves (`graphics.animated`); a "zoom" said out loud gets a
     punch-in automatically. Add `{"type": "zoom", "at": ...}` punches only where STYLE.md allows.
   - **B-roll Library** (Drive → Video Autopilot → B-roll Library: the user's job-site and
     filming clips, kept there permanently): only for a video whose `library_broll` is true (its
     name has "broll", e.g. "IMG_8400 broll") or whose Feedback asks for B-roll. Add **3–4** clips:
     1. `python -m autopilot.cli library` lists every clip with its description and the last
        videos that used it. For clips with no description, run `library-preview`, Read each
        sheet, and write a one-line description of what it shows (job, work being done, people,
        before/after, drone...) into `broll_catalog.json` under its id (`name`, `description`,
        `used: []`).
     2. Pick the clips that best match what's being said at that moment (a job site while talking
        about the work, the team while talking about crews...). Prefer clips not used in the last
        few videos. Use a different part of a long clip (`"from"`) if it was used recently.
     3. Add each as `{"type": "broll", "asset": "<library file name>", "at": "...", "duration":
        2–4}`: each clip runs 2–4s (the editor enforces it), not in the first 3s, not over a
        heading's first seconds. Play **most of them back to back** (the user's preference): pin
        the first clip of a run to a phrase and give the next ones `"follows": true` instead of
        `at`, over a stretch where the speaker describes the work (e.g. 3 back to back, 1 on its
        own later).
     `edit-raw` and `revise` copy the clips in; the library is never changed. `to-review` and
     `revise` log the use in `broll_catalog.json`: commit it with the run's other changes.
   - **proof** and **broll** from the video's own folder: only for the files in `assets`, which the user picked for this
     video. Never add b-roll or screenshots to a video that came without them. Use every file
     they gave, once each, at the moment it fits best: Read each image, and run `analyze` on each
     b-roll clip and look at its sheet.png. Show a screenshot while the claim it backs up is said
     (e.g. a revenue screenshot on "$96,000"), and b-roll while that job, place or service is
     talked about. If a file doesn't match anything said, place it where it fits best and mention
     it in the email.
   If a phrase isn't found, the error names it: pick wording that's in timeline.json.
3. Check the result before anyone sees it:
   `python -m autopilot.analyze <work>/edited.mp4 <work>/check`, then Read `check/sheet.png`
   and `check/hook.png`. First check orientation: if people are sideways or upside down, the
   phone saved the clip with the wrong orientation tag. Re-run with
   `--style-override '{"rotate": N}'`, where N is how far to turn it clockwise (90, 180 or 270)
   so the person is upright, and check again. Never rotate a video that's already upright.
   Then look for captions that are cut off or covering faces (captions must sit below the face:
   if they touch it, lower `captions.position_from_bottom`, not below 0.20), a wrong crop,
   a bad first frame, or an edit under 3s (which means transcription failed). Fix it with
   `edit-raw <id> --style-override '<json>'` (for example, raise `captions.position_from_bottom`
   if captions cover a face). Also check the graphics: grab a frame inside each overlay
   (`ffmpeg -ss <t> -i <work>/edited.mp4 -frames:v 1 <png>`) and make sure no card covers the
   face or captions, and nothing is cut off. Fix it in overlays.json (`"position": "above"`,
   fewer items, shorter labels) and re-run `edit-raw`.
   Animated cards move, so check each one twice: once just after it lands and once when its last
   item is in (a count-up must end on the said number, a checklist fully ticked). If the user asks
   for "no animations" or "static graphics", use `--style-override '{"graphics":{"animated":false}}'`;
   "no zooms" also means `{"graphics":{"auto_zoom_words":[]}}`.
4. Write `<work>/caption.txt` following the caption rules in STYLE.md: a hook first line
   (it is also the YouTube Shorts title, so under 100 characters),
   1–3 short lines built from what's actually said in the transcript, and a call to action.
   No hashtags. Don't make up claims that aren't in the video.
5. `python -m autopilot.cli to-review <id> <work>`, which returns `folder_id` and `link`.
   A plain video gets a new review folder; a 1-Raw folder moves into 2-Review whole. The plan
   (overlays.json) is saved there too, so revisions keep the graphics.
6. If `auto_post` is true: run `approve <folder_id>` instead of asking for review. It then
   gets scheduled in step 4 with the other approved videos.

## 3. Review folders with `feedback` text
YouTube-style folders: apply the Feedback with the youtube-edit skill (its Drive pipeline step 7) and
finish with `revise <folder_id> --edited <work>/edited.mp4`. The rest of this section is for Reels.
The user wrote what to change in that folder's Feedback doc. Turn it into style overrides,
using only keys that exist in style.json:
- "captions bigger" → `{"captions":{"size":96}}`; "cut tighter" → `{"cuts":{"max_pause":0.2}}`
- "no zooms" → `{"punch_in":{"enabled":false}}`; "fill the screen" → `{"reframe":"crop"}`
- "sideways" / "upside down" → `{"rotate":90}` (or 180/270, clockwise; check a frame to pick)
Each folder keeps its own overrides in `style-override.json`, so a revision only needs the new change.
Then `python -m autopilot.cli revise <folder_id> --style-override '<json>'`.
If the feedback is about graphics ("remove the checklist", "more pop-ups", or "add this b-roll"
after the user dropped a new clip or screenshot into the review folder, which makes it one of that
video's assets), run `get-plan <folder_id> <work>`, edit `<work>/overlays.json`, then
`revise <folder_id> --overlays <work>/overlays.json` (plus `--style-override` if needed).
If the feedback asks to combine clips ("IMG_8392 should go before IMG_8393"), write
`<work>/parts.json` as `{"parts": ["IMG_8392.MOV", "IMG_8393.MOV"]}` (file names in the folder, in
play order), remove any `broll` overlay that used one of those clips, join and transcribe them
first (`get-plan`, then cut retakes as in step 2.2 on the new numbered transcript), and run
`revise <folder_id> --parts <work>/parts.json --cuts <work>/cuts.json --overlays <work>/overlays.json`.
A new clip order throws away the old transcript and cuts. The same file works for a new 1-Raw folder
whose clips are all meant to be one video: write it in `<work>` before the first `edit-raw`.
If the feedback asks for B-roll ("add B-roll", "more B-roll", "different clip"), use the B-roll
Library as in step 2.2: `get-plan`, add or swap `broll` overlays, then `revise --overlays`.
If the feedback is about repeated lines, flubs or words to remove, run `get-plan <folder_id> <work>`
(this also brings the video's `words.json`), then `python -m autopilot.retakes <work>`, fix
`<work>/cuts.json` as in step 2.2, and `revise <folder_id> --cuts <work>/cuts.json`.
If the feedback is about the caption text, write a new caption file and run
`set-caption <folder_id> <file>`.
Log every piece of feedback in LEARNINGS.md → Feedback log (date, video, what was asked,
what you changed). Then decide whether it becomes a permanent rule (see step 5).
If you can't do what's asked (a particular song, b-roll they didn't provide), say so in the email and log it as
"not supported yet", so repeated requests show what to build next.

## 4. Approved folders (`approved`)
Re-run `status` so videos approved in step 2 are included, then schedule them all in one command,
in the order listed: `python -m autopilot.cli post <id1> <id2> ...`.
This spreads them one per day starting tomorrow, each at the earliest open time that day
(12:30 PM, otherwise 3:00 PM Eastern), and skips full days. Upload-Post holds each post
until its time. The booked slots are kept in the "Posting schedule" doc in the Drive root folder.
Any video that errors stays in 3-Approved and gets retried on the next run; include the error in the email.

## 5. Learn from this run
Update LEARNINGS.md using what happened in steps 3 and 4:
- **Make feedback permanent** (update `style.json` for edit settings, `STYLE.md` for caption
  rules, and add it under "Rules learned" with its source) when either:
  - the user says it's lasting ("always", "every time", "from now on", "never"), or
  - the same kind of request shows up in the feedback log for **2 or more different videos**.
  A one-off request about a single video stays a one-off.
- **Caption edits:** every `post` result has `caption_edited`, `caption_original` and
  `caption_final`. If the user edited the caption, compare the two versions and log what
  they changed (shorter? different hook? removed emojis or hashtags? different call to action?).
  Patterns that show up twice become caption rules in STYLE.md.
- **Scorecard:** for each posted video, `revisions == 0` and `caption_edited == false`
  counts as "approved with no changes". Update the overall and last-10 counts.
- When the last 10 are at least 9 of 10 approved with no changes, say so in the email and
  suggest the user turn on auto-post.
- Never contradict a newer rule with an older one. If new feedback conflicts with a learned
  rule, the newer feedback wins: update the rule and note the change.
Commit and push the changed files under `styles/` (and `broll_catalog.json`), with a message
like "Learn: bigger captions (asked on 2 videos)".

YouTube style: also apply its "save this to the skill" idea: a lasting editing note becomes one plain
rule in `.claude/skills/youtube-edit/SKILL.md` (in the section it belongs to), and the log goes in
`styles/youtube/LEARNINGS.md`. Its caption edits are title/description edits.

Learning stays within a style: feedback on an organic video changes only the organic files,
unless the user says it applies to every style (like "no hashtags").

## 6. Tell the user
Send one email to `notify_email` from config.json with the Gmail connector. Subject:
"Video Autopilot: N ready for review, M scheduled". List each scheduled video with its day and time. Include, for each video:
- the review folder link, its style (Ad, Organic or YouTube), and a one-line summary (length before/after, what you changed)
- how to respond: **approve** by moving the folder into `3-Approved`; **request changes** by
  typing them in the folder's `Feedback` doc. Changes get picked up at the next 6 PM run.
Add a short "What I learned" line whenever a new rule was added, so the user can see it
getting better (and can correct a rule that's wrong).
Skip the email if nothing happened.
