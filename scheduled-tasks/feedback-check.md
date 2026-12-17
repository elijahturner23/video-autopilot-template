Run the evening feedback check of the video pipeline for the {{REPO}} repository.

1. Make sure you are on the latest `main` branch of that repo (git fetch origin main && git checkout main && git pull). If the repo isn't checked out, clone it.
2. Read the `edit-video` skill (.claude/skills/edit-video/SKILL.md). It covers all three editing styles (Ad, Organic and YouTube). Each video has a `style`, and you use that style's files in `styles/<style>/`. In this run do ONLY these parts of it:
   - Step 1: `python -m autopilot.cli status`.
   - Step 3: for every review folder (any style) whose Feedback doc has text, apply the feedback exactly as step 3 describes (revise, get-plan/--overlays for graphics and B-roll Library clips, --cuts for repeated lines, set-caption for caption text) and log it in that style's LEARNINGS.md. YouTube-style folders are long-form: apply their feedback with the youtube-edit skill's "Drive pipeline" step 7 (.claude/skills/youtube-edit/SKILL.md) and finish with `revise <folder> --edited <work>/edited.mp4`. If `hyperframes --version` fails, run `npm install -g hyperframes@0.9.83` first.
   - Step 5: update the style's LEARNINGS.md from that feedback (make rules permanent per its rules).
   - Step 6: if at least one video was revised, email the notify_email in config.json with the Gmail connector. Subject "Video Autopilot: N revised". For each video, include the review folder link, its style, what was asked and what you changed, and how to respond (approve by moving the folder to 3-Approved, or write more changes in Feedback).
   Do NOT edit new raw videos and do NOT schedule approved videos. The daily run does those.
3. Commit any changes under `styles/`, to `broll_catalog.json` and to `.claude/skills/youtube-edit/SKILL.md`, and push them to `main`.

If there is no feedback anywhere, stop without emailing. If something fails, still email and say exactly what failed.
