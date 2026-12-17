# Video Autopilot

Raw videos dropped in Google Drive get edited, sent for review, and posted to Instagram (auto-shared to Facebook), TikTok and YouTube Shorts, or, from the YouTube editing style folder, edited as a long-form 16:9 video and posted to YouTube only.

- Start here in a new session: `.claude/skills/autopilot-ops/SKILL.md` (how to run things from chat, scheduled tasks, environment, the user's preferences, lessons learned)
- Pipeline runbook: `.claude/skills/edit-video/SKILL.md`
- Learning a style from examples: `.claude/skills/study-examples/SKILL.md`
- Long-form YouTube videos (16:9), the `youtube` style: `.claude/skills/youtube-edit/SKILL.md` (from the WeAreNoCode kit; its motion rules and formats also power the Reels graphics in `autopilot/overlays.py`)
- Three editing styles, `ad`, `organic` (Reels) and `youtube` (long-form, edited with HyperFrames), each in `styles/<style>/`: `style.json` (settings `autopilot/edit.py` reads), `STYLE.md` (the reasoning and caption rules) and `LEARNINGS.md` (what the pipeline has learned from the user's feedback and caption edits for that style).
- Drive folder IDs and the `auto_post` switch: `config.json` (built by `python -m autopilot.init_drive` at setup)
- **Every style starts unlearned** (`"learned": false` in its `style.json`). It is learned only from this business's own example videos, so no two businesses look alike. Never edit in an unlearned style.
- Pop-up graphics, b-roll and proof screenshots: `autopilot/overlays.py` (plan format). B-roll and screenshots come from that video's own folder in `1-Raw`, or, for videos with "broll" in the name (or Feedback asking for it), 3–4 clips (2–4s each) copied from the permanent Drive folder Video Autopilot → `B-roll Library` (described in `broll_catalog.json`; the library is never changed).

Drive: Video Autopilot → `Ad editing style`, `Organic editing style` and `YouTube editing style`, each with the same folders. A video is edited in the style of the folder it's dropped in. Flow inside a style: `1-Raw` (a video, or a folder with the video plus its b-roll and screenshots; the longest video, or one named "raw"/"main", is the footage) → (edit) → `2-Review/<video>/` → user moves the folder → `3-Approved` → (schedule via Upload-Post, one per day at 12:30 or 3:00 PM ET) → `4-Posted`. All styles share one "Posting schedule" doc in the Video Autopilot folder: ad and organic never post in the same slot, and YouTube has its own lane (3 PM first).
Runs once a day (daily run, default 5:37 PM in the owner's timezone) plus an evening feedback check; their prompts are in `scheduled-tasks/`. Posting times and timezone: `config.json` → `schedule`.

Secrets come from the environment: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REFRESH_TOKEN, UPLOAD_POST_USER. The Upload-Post API key is a network secret the proxy adds to api.upload-post.com requests. Never print or commit them.
