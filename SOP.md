# Video Autopilot: Setup Guide

When you're done, you'll film a video, drop it into a Google Drive folder, and that's it. Every
evening, Video Autopilot edits your new videos **in your own style**, emails you a link to review
them, and posts the ones you approve to **Instagram, Facebook, TikTok, YouTube Shorts and YouTube**.

This guide walks you through every click. Do the steps in order and don't skip any.

| | |
|---|---|
| ⏱️ **Time** | About 90 minutes, done once. You can stop and come back at any step. |
| 💻 **You need** | A laptop or desktop computer (not a phone), plus your phone for Instagram. |
| 💳 **Costs** | A paid Claude plan (Pro or higher) and a paid Upload-Post plan. Everything else is free. |

---

## 🤝 Want Claude to coach you through it? (recommended)

You can have Claude walk you through this guide one step at a time, wait for you, and help when
you're stuck:

1. Open **claude.ai** and start a **new chat**.
2. Copy this whole box and paste it in as your first message:

```text
I'm setting up Video Autopilot for my business. The setup guide is here:
https://raw.githubusercontent.com/elijahturner23/video-autopilot-template/main/SOP.md
Open it and be my coach. Walk me through it ONE step at a time, starting at Step 1. For each step,
tell me exactly what to click and type, then wait until I say "done" before moving on. If I'm stuck,
ask me for a screenshot and tell me what to do next. Never ask me to paste passwords, keys or tokens
into this chat; remind me to keep them in my private notes. When we reach Step 19, give me the
install message to paste into Claude Code.
```

3. If Claude says it can't open the link, scroll to the top of this page, select everything on it,
   copy it, and paste it into the chat after your message.

Prefer to do it yourself? Just keep reading.

---

## 📝 Before you start: make a private note

During setup you'll collect **6 values**. Open a private note (the Notes app on your computer works)
and paste this in, so you can fill it in as you go:

```text
VIDEO AUTOPILOT SETUP (private, never share)
1. Upload-Post profile name:
2. Upload-Post API key:
3. Google Client ID:
4. Google Client secret:
5. Google Refresh token:
6. My email for review emails:
```

> 🔒 **Never paste values 2–5 into any chat, including Claude.** They only go in one settings box in Step 15.

---

# PART A: Claude and GitHub (about 15 min)

## Step 1. Get a Claude plan

1. Go to **claude.ai** and sign up (or log in).
2. Click your name in the bottom-left corner → **Settings** → **Billing** (or go to claude.ai/upgrade).
3. Choose **Pro** or higher. Video Autopilot needs **Claude Code on the web** and **scheduled tasks**,
   which the free plan doesn't include.

✅ **Done when:** you can open **claude.ai/code** and see a message box.

> On a Team or Enterprise plan? Ask your Claude admin to turn on **Claude Code** and **Scheduled tasks**
> for you (Organization settings → Capabilities).

## Step 2. Create a GitHub account

GitHub is where your copy of Video Autopilot's instructions and settings is stored. You won't need
to touch it after setup.

1. Go to **github.com/signup**.
2. Enter your email, a password and a username (for example your business name). Verify your email.
3. When it asks about plans, pick **Free**.

✅ **Done when:** you're logged in to github.com.

## Step 3. Create your private repository

1. On github.com, click the **+** in the top-right corner → **New repository**.
2. **Repository name:** type `video-autopilot`
3. Choose **Private**.
4. Leave **Add a README file** unticked. Leave everything else as it is.
5. Click **Create repository**.

✅ **Done when:** you see a page that says your repository is empty with "Quick setup" instructions.
That's correct: Claude fills it in later.

## Step 4. Connect GitHub to Claude

1. Go to **claude.ai/code**. If it asks you to connect GitHub, click the button and sign in to GitHub.
   (If it doesn't ask, go to **claude.ai/connect-github**.)
2. GitHub asks to **install the Claude app**. Choose your account, then under **Repository access**:
   - pick **Only select repositories** → select `video-autopilot`, **or** pick **All repositories**.
3. Click **Install** (or **Save**).
4. If you land on a Claude page that says **"One more step"**, click **Finish connecting GitHub**.

✅ **Done when:** at claude.ai/code, the repository picker under the message box lists
`video-autopilot`.

> **Stuck later with "Claude doesn't have GitHub access"?** Go to **github.com/settings/installations**
> → **Configure** next to **Claude** → under **Repository access** add `video-autopilot` → **Save**.
> Then go back to claude.ai/code and click **Finish connecting GitHub** if it asks.

## Step 5. Connect Gmail to Claude

This is how Video Autopilot emails you your videos to review.

1. Go to **claude.ai/customize/connectors**.
2. Find **Gmail** and click **Connect**.
3. Sign in with the Google account you want to **send** the review emails from, and click **Allow**.
4. Write the email address you want to **receive** them at in your note (value 6).

✅ **Done when:** Gmail shows as **Connected**.

---

# PART B: Your social media accounts (about 20 min)

## Step 6. Make your Instagram a professional account

Posting through other apps only works with a **Business** or **Creator** account (free).

1. Open **Instagram** on your phone → tap your **profile picture** (bottom right) → tap **☰** (top right).
2. Tap **Account type and tools** → **Switch to professional account**.
   - If you see **Switch to personal account** instead, you're already professional. Skip to Step 7.
3. Pick a category that fits your business → choose **Business** → tap **Done**.

✅ **Done when:** your profile shows a **Professional dashboard**.

## Step 7. Make Instagram Reels share to Facebook automatically

Video Autopilot posts to Instagram, and Instagram shares each Reel to your Facebook page.

1. In Instagram, tap **☰** → **Accounts Center**.
2. If your Facebook isn't listed under **Profiles**, tap **Add accounts** → **Add Facebook account**
   and log in.
3. Back in Accounts Center, tap **Sharing across profiles** (sometimes under **Connected experiences**).
4. Under **Share from**, pick your **Instagram** account.
5. Under **Share to**, pick your **Facebook page**. Then turn on **Automatically share** for **Reels**.

✅ **Done when:** the **Reels** switch is on for your Facebook page.

## Step 8. Set up Upload-Post (posts to every app for you)

Upload-Post is the service that publishes your approved videos to Instagram, TikTok and YouTube.

**8a. Sign up**
1. Go to **upload-post.com** → **Sign up**. Use your business email.
2. Choose a paid plan that includes **Instagram, TikTok and YouTube** and API access.

**8b. Create your profile**
1. In the Upload-Post dashboard, open the **profiles** page (it may be called **Users**, **Profiles**
   or **Manage users**).
2. Click the button to add one (**Add user**, **Create profile** or similar).
3. Name it your business name in lowercase, no spaces. Example: `acmeroofing`.
4. Copy the name **exactly** into your note (value 1).

**8c. Connect your accounts to that profile**
1. On that profile, click **Connect** next to **Instagram** → log in with your Instagram (it may go
   through Facebook) → approve everything it asks.
2. Click **Connect** next to **TikTok** → log in → **Authorize**.
3. Click **Connect** next to **YouTube** → sign in with the Google account that **owns your YouTube
   channel** → pick the channel → **Allow**.

**8d. Copy your API key**
1. Open **API Keys** in the dashboard menu (sometimes under **Settings**).
2. Click **Generate** / **Create API key** if there isn't one yet.
3. Copy the key into your note (value 2). 🔒 Don't paste it anywhere else.

✅ **Done when:** your profile shows Instagram, TikTok and YouTube as **connected**, and your note has
values 1 and 2.

> Stuck in the Upload-Post dashboard? Use their **chat/support** button, or take a screenshot and show
> your Claude coach.

---

# PART C: Let Video Autopilot use your Google Drive (about 20 min)

This is the longest part, but it's only clicking. You're giving **your own** Google Drive permission to
let Video Autopilot read and save videos. Use the **same Google account** for every step in Part C, the
one whose Drive you want your videos in.

> 💡 If Google asks you to pick an account at any point, always pick that same one.

## Step 9. Create a Google Cloud project

1. Go to **console.cloud.google.com** and sign in. Accept the terms if asked (you don't need to add a
   credit card).
2. At the top-left, click the **project picker** (it says **Select a project** or shows a project name).
3. Click **New project** (top-right of the pop-up).
4. **Project name:** `Video Autopilot`. Leave **Location** as it is. Click **Create**.
5. Wait about 30 seconds. Click the **project picker** again and select **Video Autopilot**.

✅ **Done when:** the top bar shows **Video Autopilot**.

## Step 10. Turn on the Google Drive API

1. In the search bar at the top, type `Google Drive API` and click the result with that name
   (under **Marketplace** or **Products**).
2. Click the blue **Enable** button.

✅ **Done when:** the button says **Manage** and you see "API enabled".

## Step 11. Set up the sign-in screen

1. In the top search bar, type `OAuth consent screen` and click it. (It may open a page called
   **Google Auth Platform**.)
2. Click **Get started**.
3. **App information:** App name `Video Autopilot`. **User support email:** pick your email. Click **Next**.
4. **Audience:** choose **External**. Click **Next**.
5. **Contact information:** type your email. Click **Next**.
6. Tick **I agree to the Google API Services: User Data Policy**. Click **Continue**, then **Create**.

✅ **Done when:** you see an **Overview** page for Video Autopilot.

## Step 12. Publish it (so your login doesn't expire every week)

1. In the left menu, click **Audience**.
2. Under **Publishing status** it says **Testing**. Click **Publish app** → **Confirm**.

✅ **Done when:** it says **In production**.

> Google may mention "verification". You **don't** need it: you're the only person who will use this.

## Step 13. Create your keys (Client ID and secret)

1. In the left menu, click **Clients** → **+ Create client**. (Older screens: **Credentials** →
   **+ Create credentials** → **OAuth client ID**.)
2. **Application type:** choose **Web application**.
3. **Name:** `Video Autopilot`.
4. Scroll to **Authorized redirect URIs** → click **+ Add URI** → paste exactly:
   ```text
   https://developers.google.com/oauthplayground
   ```
5. Click **Create**.
6. A pop-up shows your **Client ID** and **Client secret**. **Copy both into your note now**
   (values 3 and 4). Google may not show the secret again. Click **Download JSON** too, as a backup.

✅ **Done when:** your note has values 3 and 4.

## Step 14. Get your Refresh token

1. Go to **developers.google.com/oauthplayground**.
2. Click the **⚙️ gear icon** in the top-right.
3. Tick **Use your own OAuth credentials**.
4. Paste your **Client ID** (value 3) into **OAuth Client ID**, and your **Client secret** (value 4)
   into **OAuth Client secret**. Click **Close**.
5. On the left, under **Step 1: Select & authorize APIs**, find the box at the bottom that says
   **Input your own scopes**. Paste exactly:
   ```text
   https://www.googleapis.com/auth/drive
   ```
6. Click **Authorize APIs**.
7. Pick your Google account. You'll see **"Google hasn't verified this app"**. That's expected: it's
   your own app. Click **Advanced** → **Go to Video Autopilot (unsafe)** → **Continue** (tick the Drive
   box if there is one) → **Continue**.
8. You're back on the Playground at **Step 2**. Click **Exchange authorization code for tokens**.
9. Copy the **Refresh token** into your note (value 5). It usually starts with `1//`.

✅ **Done when:** your note has value 5.

> Got an **"Error 400: redirect_uri_mismatch"**? Go back to Step 13 and check that the redirect URI is
> exactly `https://developers.google.com/oauthplayground`, with no slash at the end. Save, wait
> 5 minutes, and try Step 14 again.

---

# PART D: Your Claude workspace (about 10 min)

## Step 15. Create your cloud environment

This is a private settings box where your keys live safely. Claude reads them when it works, but they
never appear in the chat.

1. Go to **claude.ai/code**.
2. Under the message box, click the **repository picker** and choose `video-autopilot`.
3. Click the **environment picker** (the first control in the row under the message box). If you see
   an **Environments** or **Cloud** section, open it. Click **New environment**.
4. **Name:** `video-autopilot`

**15a. Network access**
1. Click the **Network access** row. Set **Network access** to **Limited**.
2. Keep **Allow package managers** ticked.
3. In **Allowed domains**, paste this (one per line):
   ```text
   huggingface.co
   *.hf.co
   *.huggingface.co
   www.googleapis.com
   oauth2.googleapis.com
   api.upload-post.com
   ```

**15b. Your Upload-Post key (Network secret)**
1. Click the **Network secrets** row → **Add secret**.
2. **Allowed websites:** `api.upload-post.com`
3. Under **Custom headers**:
   - **Header name:** `Authorization` (already filled in)
   - **Prefix:** change `Bearer` to `Apikey`
   - **Value:** paste your **Upload-Post API key** (value 2)
4. Click **Add**.

> On a Team or Enterprise plan the form is shorter: **Host** `api.upload-post.com`, **Token** = your
> key, **Header** `Authorization`. If there's no prefix field, ask your Claude coach what to do.

**15c. Environment variables**
1. Click the **Environment variables** row.
2. Paste this, then replace each `PASTE-…` with the value from your note (no spaces, no quotes):
   ```text
   GOOGLE_CLIENT_ID=PASTE-VALUE-3
   GOOGLE_CLIENT_SECRET=PASTE-VALUE-4
   GOOGLE_REFRESH_TOKEN=PASTE-VALUE-5
   UPLOAD_POST_USER=PASTE-VALUE-1
   ```

**15d. Setup script**
1. Click the **Setup script** row.
2. Paste this exactly (it installs the video editing tools):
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
3. Click **Add environment**.

✅ **Done when:** the environment picker shows **video-autopilot**.

> Need to change something later? Open the environment picker, hover over **video-autopilot**, and click
> the ⚙️ settings icon on the right. Save with **Save changes**.

---

# PART E: ⭐ Teach it YOUR style (about 15 min, required)

This is what makes your videos look like **you** and not like everyone else's. Video Autopilot has no
style of its own. It copies the **editing** of example videos you give it, and it won't edit anything
until it has them.

## Step 16. Pick which styles you want

| Style | Use it for | Shape |
|---|---|---|
| **Organic** | everyday Reels, TikToks and Shorts: tips, behind the scenes, stories | tall (9:16) |
| **Ad** | videos you'll run as paid ads: hook, offer, call to action | tall (9:16) |
| **YouTube** | longer videos for your YouTube channel | wide (16:9) |

Most businesses start with **Organic** only. You can add the others any time.

## Step 17. Collect 3–5 example videos for each style you picked

1. Find 3–5 videos whose **editing** you want yours to look like. Good places to look:
   - your own best-performing videos,
   - creators or brands you love, in your industry or any other.
2. Save them to your computer: download your own from Instagram or TikTok, or screen-record others
   (iPhone: Control Center → **Screen Recording**; Mac: **Shift + Command + 5**;
   Windows: **Windows + Alt + R**).
3. Put them in a folder on your computer named after the style, e.g. **Organic examples**.

Choose carefully, because it copies what it sees:
- ✅ **All examples for one style should look alike**: same kind of captions, same pace.
- ✅ Choose for the **editing**: caption font, size, colours and position, how fast the cuts are,
  zoom-ins, pop-up graphics, length, music or none. The topic doesn't matter.
- ❌ Don't mix a calm talking video with a fast meme edit in the same style.
- ❌ Don't reuse someone else's examples (including your agency's). Your feed should look like you.

## Step 18. Write your style notes (optional, strongly recommended)

1. Go to **docs.google.com** → **Blank document**. Name it e.g. **Organic style notes**.
2. Answer these in plain words:
   - **Brand colours** (hex codes if you know them, e.g. #0B3D91):
   - **Captions:** big or small? colour? highlight the word being said?
   - **Pace:** fast with no pauses, or relaxed and natural?
   - **Length:** for example "under 45 seconds"
   - **Music:** yes or no?
   - **How every video should end:** for example "Call us at 555-123-4567"
   - **Never:** for example "no emojis, no hashtags, never say 'cheap'"

You'll drop the videos and notes into Google Drive in Step 20. Claude will tell you exactly where.

✅ **Done when:** you have 3–5 example videos (and, ideally, a notes doc) for each style you picked.

---

# PART F: Install Video Autopilot (about 30 min, mostly waiting)

## Step 19. Start the install

1. Go to **claude.ai/code**.
2. Under the message box, choose:
   - **Repository:** `video-autopilot`
   - **Environment:** `video-autopilot` (the one from Step 15)
3. Copy **everything** in the box below and paste it as your message. Press **Enter**.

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
and YouTube connected. If anything is missing, tell me which step of the setup guide to redo
(Step 8 Upload-Post, Steps 9–14 Google, Step 15 environment), in plain words, and wait. Remind me that
after I change the environment I must start a new session and paste this message again.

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
  1. Tell me, click by click, how to open Video Autopilot → <that style's folder> → Examples in Google
     Drive and drag in my 3–5 example videos and my style-notes Google Doc (if I have one: right-click
     it in Drive → Organize → Move). Wait until I say they're in.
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
If you can't create them yourself, walk me through creating them at claude.ai/code/routines click by
click (New task, the schedule, repository, the video-autopilot environment, Gmail connector, the prompt).
Put both task ids in the scheduled-tasks table in .claude/skills/autopilot-ops/SKILL.md, commit and push.

STEP 8 — Wrap up.
Send me a short summary: my Drive folder link, which styles are learned, when the daily runs happen,
how to review/approve/give feedback, that I can say "always…" in Feedback to make a change permanent,
that I can add more example videos and say "re-learn my <style> style" any time, and that once I'm
happy I can say "turn on auto-post" to skip review.
````

✅ **Done when:** Claude starts working and tells you what it's doing.

## Step 20. Answer Claude's questions

Claude will now:
1. **Check your setup.** If something's wrong, it tells you which step above to redo.
2. **Ask about your business**: name, who's on camera, your email, your posting times, and anything it
   should never do.
3. **Create your Google Drive folders** and send you the link.
4. **Ask for your example videos.** Drag them from your computer into the **Examples** folder it names.
   It studies them, then tells you what it learned about your style. Correct anything that's off.
5. **Ask for one test video.** Film a short video (under 60 seconds) talking to the camera, and drop
   it in the folder it names. You'll get an email with your first edit.
6. **Turn on the daily runs** and send you a summary.

✅ **Done when:** you've received your first review email. 🎉

---

# Using it every day

1. **Film** a video and drop it into the **1-Raw** folder of the style you want
   (Google Drive → Video Autopilot → e.g. Organic editing style → 1-Raw).
   - Got extra clips or screenshots for the same video? Make a folder inside 1-Raw and put them all in
     it. The longest video (or one named "main") is the main footage.
   - Put your own job-site clips in **B-roll Library**, then add "broll" to a video's name to have some
     added to it.
2. **Every evening** you get an email with links to your new edits.
3. **Review** each one: watch **EDIT - ….mp4**. Fix the **Caption** doc if you like. Then:
   - ✅ **To post it:** drag the whole folder into **3-Approved**.
   - ✏️ **To change it:** type what you want in the **Feedback** doc ("captions smaller", "cut the first
     2 seconds"). Start with **"always…"** to make it a permanent rule. The fixed version arrives that
     evening.
4. Approved videos post **one per day** at your posting times. The **Posting schedule** doc in the
   Video Autopilot folder shows what's booked.

**Want a different look?** Swap the videos in that style's **Examples** folder, open claude.ai/code
(repository `video-autopilot`, environment `video-autopilot`) and say **"re-learn my organic style"**
(or ad / YouTube).

**Ready to skip reviewing?** Once you're happy with almost every edit, say **"turn on auto-post"**.

---

# If something goes wrong

| Problem | Fix |
|---|---|
| "Claude doesn't have GitHub access" | github.com/settings/installations → **Configure** next to Claude → add `video-autopilot` → **Save**. Then click **Finish connecting GitHub** on Claude if asked. |
| Google "redirect_uri_mismatch" | Step 13: the redirect URI must be exactly `https://developers.google.com/oauthplayground`. Wait 5 minutes and redo Step 14. |
| Claude says Drive access failed | Redo Step 14 for a new Refresh token, update it in Step 15c, then start a **new** session. |
| Drive stops working after about a week | Step 12 was skipped. Publish the app, then redo Step 14 and update Step 15c. |
| Claude says Upload-Post failed | Check that the profile name in Step 15c matches Upload-Post exactly, and that the secret in Step 15b uses prefix `Apikey`. |
| A video didn't post to one app | In Upload-Post, reconnect that account on your profile (Step 8c). |
| No review email | Check that Gmail is still **Connected** (Step 5) and look in your spam folder. |
| Any change to the environment | Changes apply to **new** sessions only. Start a new session after editing. |

Still stuck? Take a screenshot and ask Claude at claude.ai ("I'm setting up Video Autopilot and I'm
stuck on Step __, here's what I see").
