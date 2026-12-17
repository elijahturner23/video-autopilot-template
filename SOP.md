# Video Autopilot: setup SOP

Video Autopilot turns the raw videos you drop into Google Drive into finished, captioned videos, sends
them to you for review, and posts the ones you approve to Instagram (auto-shared to Facebook), TikTok,
YouTube Shorts and YouTube. It runs on its own every day.

**Your videos will look like *yours*, not like anyone else's.** The system has no style of its own. It
learns how to edit from example videos **you** give it. Until you add them, it won't edit anything.

Setup takes about 60–90 minutes, in two parts:
- **Part 1** (you, ~45 min): accounts, keys and your example videos.
- **Part 2** (Claude, ~30 min): paste one message into Claude Code and answer its questions.

**Never paste a key, password or token into the chat.** They only go into the environment settings (step 5).

---

## Part 1: Before you paste anything

### What you need
- A Claude plan that includes **Claude Code on the web** (claude.ai/code) and scheduled tasks.
- A **GitHub** account (free).
- A **Google** account with Google Drive and Gmail (the one you'll drop videos into).
- An **Upload-Post** account (paid plan that includes Instagram, TikTok and YouTube).

### 1. Instagram → Facebook auto-share (2 min)
The system posts Reels to Instagram only, and Instagram shares them to Facebook.
Instagram → Settings → **Accounts Center → Sharing across profiles** → pick your Instagram → turn on
**Automatically share → Reels** to your Facebook page.

### 2. Upload-Post: posts to every app (10 min)
1. Sign up at **upload-post.com** and pick a plan with Instagram, TikTok and YouTube.
2. Create a **profile** with a short name, e.g. your business name in lowercase (`acmeroofing`). Write it down: this is your `UPLOAD_POST_USER`.
3. In that profile, **connect** Instagram, TikTok and **YouTube** (sign in with the Google account that owns your channel).
4. Copy your **API key**. Keep it somewhere safe for step 5.

### 3. Google Drive access (15 min)
1. Go to **console.cloud.google.com** → create a project named `Video Autopilot`.
2. **APIs & Services → Library** → search **Google Drive API** → **Enable**.
3. **Google Auth Platform** (or "OAuth consent screen") → Get started → app name `Video Autopilot`, your email → Audience: **External** → Create.
4. **Audience** → **Publish app** → set it to **In production**. If you skip this, the login expires every 7 days. You don't need Google verification for your own use.
5. **Clients** (or Credentials) → **Create client** → type **Web application** → under *Authorized redirect URIs* add
   `https://developers.google.com/oauthplayground` → Create. Keep the **Client ID** and **Client secret**.
6. Open **developers.google.com/oauthplayground** → gear icon (top right) → tick **Use your own OAuth credentials** → paste the Client ID and secret.
7. In the left box type `https://www.googleapis.com/auth/drive` → **Authorize APIs** → sign in with the Google account whose Drive you'll use. If you see "Google hasn't verified this app", click Advanced → Continue.
8. Click **Exchange authorization code for tokens** → copy the **Refresh token**.

### 4. GitHub + Claude (5 min)
1. Connect GitHub to Claude at **claude.ai/connect-github** and install the Claude GitHub app when it asks (give it access to the repo below).
2. On github.com create an **empty private repo** called `video-autopilot`. Don't add a README.
3. On claude.ai → **Settings → Connectors**, connect **Gmail** (so it can email you each day's videos).

### 5. Cloud environment (10 min)
Go to **claude.ai/code**, pick your `video-autopilot` repo, and open the **cloud environment menu** in the
session's title bar → **Add environment** (or Edit an existing one). Name it `video-autopilot`.

**Network access** → Limited, with *Allow package managers* ticked → **Allowed domains**:
```
huggingface.co
*.hf.co
*.huggingface.co
www.googleapis.com
oauth2.googleapis.com
api.upload-post.com
```

**Network secrets → Add secret** (your Upload-Post API key):
- Name: `Upload-Post`
- Allowed websites: `api.upload-post.com`
- Custom header: Name `Authorization`, Prefix `Apikey`, Value = your Upload-Post API key

**Environment variables** (from step 2 and step 3):
```
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GOOGLE_REFRESH_TOKEN=...
UPLOAD_POST_USER=your-upload-post-profile-name
```

**Setup script:** paste this:
```bash
#!/bin/bash
set -e
command -v ffmpeg >/dev/null || (apt-get update -q && apt-get install -y -q ffmpeg)
python3 -m pip install -q --ignore-installed cffi cryptography
python3 -m pip install -q faster-whisper "av<16" google-api-python-client google-auth requests
python3 -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"
command -v hyperframes >/dev/null || npm install -g -s hyperframes@0.9.83
python3 -m pip install -q numpy
```

**Repositories:** add `video-autopilot` if that option is offered. Save.

### 6. ⭐ Collect YOUR style examples (15 min, required)
This is what makes your videos look like you and nobody else. There are three editing styles. Set up
the ones you'll use (most businesses start with Organic):

| Style | What it's for | Format |
|---|---|---|
| **Organic** | everyday Reels/TikToks/Shorts: tips, behind the scenes, stories | vertical 9:16 |
| **Ad** | videos you'll run as paid ads: hook, offer, call to action | vertical 9:16 |
| **YouTube** | long videos for your YouTube channel | horizontal 16:9 |

For **each** style you want, gather **3–5 example videos** whose *editing* you want copied. Download
them (save from your own accounts, or screen-record/download ones you admire) and have them ready on
your computer or in Drive. Claude will tell you exactly where to drop them in Part 2.

Pick examples carefully, because it copies what it sees:
- **All examples in one style should look alike.** Mixing a calm talking-head video with a fast meme edit gives a muddled result.
- Choose for the **editing**, not the topic: caption font, size, colours and position; how fast the cuts are; zooms; on-screen graphics; length; music or none.
- Your own best-performing videos are great examples. So are creators or brands in or outside your industry whose look you love.
- **Don't reuse another business's examples** (including your agency's). Your feed should look like you.

Also write a short **style notes** Google Doc per style (optional but strongly recommended), e.g.:
> Brand colours #0B3D91 and #FFC20E. Big bold white captions, current word in yellow. Fast cuts, no
> dead air. Under 45 seconds. No music. End every video with "Call us at …". Never use emojis.

---

## Part 2: Paste this into Claude Code

Start a **new session** at **claude.ai/code** on your `video-autopilot` repo, using the
`video-autopilot` environment from step 5. Copy **everything** in the box below and paste it as your
first message. Then answer Claude's questions.

````text
Set up Video Autopilot for my business in this repository, following this SOP exactly. Talk to me in
plain language (no code or file paths unless I ask), tell me what you're doing at each step, and stop
and tell me plainly if anything fails. Never ask me to paste keys or tokens into the chat.

STEP 1 — Get the code.
Clone the public template https://github.com/elijahturner23/video-autopilot-template into a temp
folder, copy all of its files (not its .git folder) into this repository, commit
"Install Video Autopilot" and push to main. If this repo already has a CLAUDE.md for Video Autopilot,
skip this step. Then read CLAUDE.md and .claude/skills/autopilot-ops/SKILL.md and follow them from now on.

STEP 2 — Check the environment.
Without printing any values, check that GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GOOGLE_REFRESH_TOKEN
and UPLOAD_POST_USER are set, that ffmpeg, faster_whisper and hyperframes are installed (if not, run
setup.sh yourself), that Drive answers (list my Drive root), and that a GET to
https://api.upload-post.com/api/uploadposts/users works and shows my profile with Instagram, TikTok
and YouTube connected. If anything is missing, tell me exactly which setting to fix in Part 1 and wait.

STEP 3 — Learn about my business.
Ask me these, all in one message, and wait for my answers:
  a) Business name, what we do, where, and who our customers are.
  b) Who appears on camera, and how on-screen text should refer to us ("me"/"I" or "we").
  c) Which styles I want: Organic, Ad, YouTube (any combination).
  d) Which email should get the daily review emails.
  e) My timezone, and the two daily posting times I want (default 12:30 PM and 3:00 PM).
  f) Anything you should NEVER do (words, claims, emojis, hashtags, competitors, topics).
  g) Whether you may merge your own code fixes into main without asking me each time.
Write the answers into the owner section of .claude/skills/autopilot-ops/SKILL.md, set notify_email
and schedule (timezone, slots) in config.json, and put my never-do rules under "Rules learned" in each
chosen style's LEARNINGS.md.

STEP 4 — Build my Drive folders.
Run `python -m autopilot.init_drive --email <my email>`. It creates "Video Autopilot" in my Drive with
"Ad editing style", "Organic editing style" and "YouTube editing style" (each with 1-Raw, 2-Review,
3-Approved, 4-Posted and Examples) and a "B-roll Library", and writes the folder ids into config.json.
Then run `python -m autopilot.cli status` to prove it works. Commit and push. Send me the link to the
"Video Autopilot" folder.

STEP 5 — Learn MY style (required — never skip or fake this).
Every style starts as "learned": false and the system refuses to edit in it. For each style I chose:
  1. Tell me to drop my 3–5 example videos (and my style-notes Google Doc, if I have one) into
     Video Autopilot → <that style's folder> → Examples, and wait until I say they're in.
  2. Check the Examples folder actually has at least 3 videos. If not, tell me and wait.
  3. Run the study-examples skill for that style. Learn only from MY examples and notes. Do not keep
     or copy anyone else's style. Set "learned": true when done.
  4. Tell me in plain words what you learned (captions, colours, pacing, zooms, length, music,
     caption-writing tone) and ask if anything's off. Adjust if I say so.
Commit and push styles/ after each style. For styles I didn't choose, leave "learned": false.

STEP 6 — Test run.
Ask me to drop one short raw video (under 60 seconds, talking to camera) into the 1-Raw folder of one
learned style. Then follow the edit-video skill for just that video: edit it, put it in 2-Review,
and email me the review link. Explain how I review: watch the EDIT video, edit the Caption doc if I
want, write changes in the Feedback doc, or move the whole folder into 3-Approved to post it.

STEP 7 — Turn on the daily runs.
Create two scheduled tasks with create_trigger, each starting a fresh session in this environment on
this repo, with the Gmail connector attached and push notifications on:
  - "Video Autopilot daily run": daily at 5:37 PM in my timezone (use CRON_TZ), prompt = the text of
    scheduled-tasks/daily-run.md with {{REPO}} replaced by this repo's owner/name.
  - "Video Autopilot feedback check": daily at 7:55 PM in my timezone, prompt = the text of
    scheduled-tasks/feedback-check.md with {{REPO}} replaced the same way.
Put both task ids in the scheduled-tasks table in .claude/skills/autopilot-ops/SKILL.md, commit and push.

STEP 8 — Wrap up.
Send me a short summary: my Drive folder link, which styles are learned, when the daily runs happen,
how to review/approve/give feedback, that I can say "always…" in Feedback to make a change permanent,
that I can add more example videos and say "re-learn my <style> style" any time, and that once I'm
happy I can say "turn on auto-post" to skip review.
````

---

## After setup: how you use it every day
1. **Film**, then drop the video into the right style's **1-Raw** folder. Got extra clips or screenshots
   for it? Put them all in one folder inside 1-Raw (the longest video, or the one named "raw"/"main", is the main footage).
   Name a video with "broll" in it to have clips from your **B-roll Library** added.
2. **Each evening** you get an email with links to your new edits.
3. **Review:** watch `EDIT - ….mp4`. Fix the Caption doc if you like. Then either
   - ✅ move the whole folder into **3-Approved** to post it, or
   - ✏️ write what to change in **Feedback** ("captions smaller", "cut the first 2 seconds"). Start with
     "always…" to make it a permanent rule.
4. Approved videos are scheduled **one per day** at your posting times. The **Posting schedule** doc in
   the Video Autopilot folder shows what's booked.

Want a different look later? Swap the videos in that style's **Examples** folder and tell Claude
**"re-learn my organic style"** (or ad / YouTube).
