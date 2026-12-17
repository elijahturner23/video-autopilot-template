Run the video pipeline for the {{REPO}} repository.

1. Make sure you are on the latest `main` branch of that repo (git fetch origin main && git checkout main && git pull). If the repo isn't checked out, clone it.
2. Invoke the `edit-video` skill (.claude/skills/edit-video/SKILL.md) and follow it exactly from start to finish, for all three editing styles (Ad, Organic and YouTube): edit new raw videos and folders in each style's 1-Raw (adding 3–4 B-roll Library clips of 2–4 seconds each to videos with "broll" in the name), apply feedback written in review folders, schedule approved videos, update the style's LEARNINGS.md, and email the summary to the notify_email in config.json using the Gmail connector.
   Skip any style whose styles/<style>/style.json still says "learned": false, and say in the email that it needs example videos first.
   YouTube-style videos are long-form (16:9, posted to YouTube only): edit them with the youtube-edit skill's "Drive pipeline" (.claude/skills/youtube-edit/SKILL.md), at most one new YouTube video per run. If `hyperframes --version` fails, run `npm install -g hyperframes@0.9.83` first.
3. Commit any changes under `styles/`, to `broll_catalog.json` and (for YouTube "save this to the skill" rules) to `.claude/skills/youtube-edit/SKILL.md`, and push them to `main`.

If something fails (Drive access, transcription, rendering, Upload-Post), still send the email and say exactly what failed.
