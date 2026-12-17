---
name: study-examples
description: Learn an editing style (ad, organic or youtube) from example videos in that style's Drive Examples folder (or local files) and write it into styles/<style>/style.json and STYLE.md. Use when the user adds example videos, says "copy this style", "make it look like this", or asks to re-learn the style.
---

# Study example videos

You can't watch video directly, so break each example into stats, frame sheets and a
transcript, look at those, and turn what you see into concrete settings.

Each style has its own examples and files: Drive → Video Autopilot → Ad editing style / Organic
editing style → Examples, and `styles/ad/` / `styles/organic/` in the repo. Work out which style
the user means (ask if it's unclear). Below, `<style>` is `ad` or `organic`.

**youtube** is long-form 16:9, edited by the youtube-edit skill, so its `style.json` has none of the
Reels keys: don't add them. Measure the examples the same way (or with the skill's `teardown.py`),
then write what you learn into `styles/youtube/STYLE.md`, and the look (colours, font, card style,
motion, pacing) into `.claude/skills/youtube-edit/kit/STYLE-GUIDE.md` and the matching rules and
`:root` colour tokens of `.claude/skills/youtube-edit/scripts/compose.py`, as that skill's "Make it
yours" describes. Run the skill's tests after touching compose.py.

## Steps

Never invent a style or copy one from another business. Only learn from this owner's own
examples and notes. If the Examples folder is empty, stop and ask them to add 3–5 videos.


1. Get the examples:
   `python -m autopilot.cli examples <style> work/examples/<style>`
   (Any Google Doc in Examples/ is the user's notes on what they like. Read it first: it
   beats your own guesses.)
2. For each video:
   `python -m autopilot.analyze "work/examples/<style>/<file>" "work/analysis/<style>/<name>"`
3. Look at `hook.png` (first 3 seconds) and `sheet.png` (whole video) with the Read tool,
   and read `stats.json` and `transcript.txt`. Note:
   - **Pacing:** `avg_shot_seconds`, cut density, how quickly dead air is cut, `words_per_minute`
   - **Hook:** what happens in the first 1–2s (text on screen, mid-sentence start, zoom)
   - **Captions:** position (fraction from bottom), size relative to frame, case, words per
     line, colors, highlight of the current word, outline/box, font weight
   - **Framing:** full-bleed crop vs blurred background, punch-in zooms between cuts
   - **Audio:** music under speech?, `loudness_lufs`
   - **Length**, and caption-writing style (hook line, emojis, hashtags, CTA)
4. Average across the examples, then update `styles/<style>/style.json` with values the editor supports,
   and set `"learned": true` in it (until then `edit-raw` refuses to edit in that style)
   (see the keys in that file). Map what you saw to settings, e.g.
   avg shot ≈ 1.5s → `punch_in.every_n_cuts: 2` (zoom alternates in/out on every cut; 1 never zooms); tight jump cuts → `cuts.max_pause: 0.2`.
5. Write `styles/<style>/STYLE.md`: the observations, the settings you chose and why, and the
   caption-writing rules (tone, length, CTA) that `edit-video` follows. Keep the rules under
   "Rules learned" in that style's LEARNINGS.md (e.g. no hashtags): they're the user's own. Note
   anything the editor can't do yet, such as b-roll, sound effects or animated titles.
6. Check: re-edit one recent raw video with the new style
   (`python -m autopilot.edit <video> <work> --style <style>`), run `analyze` on the result, and
   compare its `sheet.png` with an example's side by side. Adjust and repeat once if it's off.
7. Commit and push `styles/<style>/` so scheduled runs use it.
