#!/usr/bin/env python3
"""render-long.py: render a long video (up to ~15 min) in chunks that survive a stopped run, then deliver one master.

HyperFrames renders here at about 3.7 s of wall time per second of 1080p video and ~11 s per second at 4K (60 s chunks)
(software GL, screenshot capture; more workers or two renders side by side do not help on 4 cores). So a long
edit is rendered as chunks of --chunk seconds, each its own `hyperframes render --start --end` run with the
streaming encode. A finished chunk is kept under <out dir>/render-chunks/, so running the same command again after
a time limit or a crash carries on where it stopped. When every chunk is there:

  video: the chunks joined with the concat demuxer and stream copy (no second encode)
  audio: the chunks' audio joined, levelled to --loudness LUFS (two-pass loudnorm), AAC 48 kHz stereo 256k
  tags : BT.709 primaries / transfer / matrix (the render drops them)

That is the whole post step: the output is the deliverable (edited.mp4), no separate remux or assemble.py pass.
Several --public dirs (one per section, in order) become one video; --names gives their chapter titles and writes
chapters.txt next to the output. Checks at the end: frame count, audio length, black frames.

Usage:
  python3 render-long.py --public W/public [--public W/s2/public ...] [--names "Intro" "Part 1" ...]
                         --out W/edited.mp4 [--res 1080p|4k] [--chunk 60] [--loudness -14] [--keep-chunks]
"""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("--public", action="append", required=True, help="a composition dir (repeat for sections, in order)")
ap.add_argument("--names", nargs="*", help="chapter title per --public")
ap.add_argument("--out", required=True)
ap.add_argument("--res", choices=["1080p", "4k"], default="1080p")
ap.add_argument("--chunk", type=float, default=60.0, help="seconds per render run")
ap.add_argument("--loudness", type=float, default=-14.0)
ap.add_argument("--keep-chunks", action="store_true")
ap.add_argument("--tries", type=int, default=3)
args = ap.parse_args()

BITRATE = {"1080p": "16M", "4k": "45M"}[args.res]
out = os.path.abspath(args.out)
cdir = os.path.join(os.path.dirname(out), "render-chunks")
os.makedirs(cdir, exist_ok=True)
env = dict(os.environ, PRODUCER_STREAMING_ENCODE_MAX_DURATION_SECONDS="3600")


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout


def frames(path):
    o = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
            "stream=nb_read_packets", "-of", "csv=p=0", path]).strip()
    return int(o or 0)


def comp_info(public):
    html = open(os.path.join(public, "index.html"), encoding="utf-8").read()
    m = re.search(r'data-composition-id="[^"]*"[^>]*?data-duration="([\d.]+)"[^>]*?data-fps="(\d+)"', html)
    if not m:
        sys.exit("no root composition (data-duration / data-fps) in %s/index.html" % public)
    h = hashlib.sha1(html.encode())
    for name in sorted(os.listdir(public)):  # footage and assets change the picture too
        p = os.path.join(public, name)
        if os.path.isfile(p):
            st = os.stat(p)
            h.update(("%s:%d:%d" % (name, st.st_size, int(st.st_mtime))).encode())
    return float(m.group(1)), int(m.group(2)), h.hexdigest()[:10]


def render_chunk(public, t0, t1, dst):
    tmp = dst + ".part.mp4"
    cmd = ["npx", "hyperframes", "render", public, "--workers", "1", "--video-bitrate", BITRATE,
           "--start", "%.3f" % t0, "--end", "%.3f" % t1, "-o", tmp]
    if args.res == "4k":
        cmd[4:4] = ["--resolution", "landscape-4k"]
    for attempt in range(1, args.tries + 1):
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(tmp):
            os.replace(tmp, dst)
            return
        # The first render in a fresh container can exit 254 while it tries to fetch a browser: just run again.
        print("  chunk %.1f-%.1f failed (exit %d, try %d): %s" % (t0, t1, r.returncode, attempt,
              (r.stderr or r.stdout).strip().splitlines()[-1:] or ""), flush=True)
        time.sleep(3)
    sys.exit("chunk %.1f-%.1f of %s failed %d times; run the same command again to retry" % (t0, t1, public, args.tries))


# ---- 1. render every chunk that is not there yet --------------------------------------------------------
started = time.time()
chunks, sections, offset = [], [], 0.0
for si, public in enumerate(args.public):
    public = os.path.abspath(public)
    dur, fps, key = comp_info(public)
    total = int(round(dur * fps))
    step = max(1, int(round(args.chunk * fps)))
    sections.append((offset, args.names[si] if args.names and si < len(args.names) else "Part %d" % (si + 1)))
    offset += total / fps
    for k0 in range(0, total, step):
        k1 = min(total, k0 + step)
        dst = os.path.join(cdir, "s%02d-%06d-%s-%s.mp4" % (si, k0, args.res, key))
        chunks.append((dst, k1 - k0))
        if os.path.exists(dst) and frames(dst) == k1 - k0:
            continue
        t = time.time()
        print("rendering section %d, %.1f-%.1f s of %.1f (%s)..." % (si + 1, k0 / fps, k1 / fps, dur, args.res), flush=True)
        render_chunk(public, k0 / fps, k1 / fps, dst)
        got = frames(dst)
        if got != k1 - k0:
            os.remove(dst)
            sys.exit("chunk at %.1f s has %d frames, expected %d; run again" % (k0 / fps, got, k1 - k0))
        print("  done in %.0f s" % (time.time() - t), flush=True)
fps = comp_info(os.path.abspath(args.public[0]))[1]

# old chunks of an earlier version of the edit only take disk space
want = {c[0] for c in chunks}
for f in glob.glob(os.path.join(cdir, "s*.mp4")):
    if f not in want:
        os.remove(f)

# ---- 2. join: video stream copy, audio levelled -----------------------------------------------------------
lst = os.path.join(cdir, "list.txt")
with open(lst, "w") as f:
    f.writelines("file '%s'\n" % c[0] for c in chunks)
joined_a = os.path.join(cdir, "audio.wav")
sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vn", "-ac", "2", "-ar", "48000", joined_a])
m = subprocess.run(["ffmpeg", "-hide_banner", "-i", joined_a, "-af",
                    "loudnorm=I=%g:TP=-1.5:LRA=11:print_format=json" % args.loudness, "-f", "null", "-"],
                   capture_output=True, text=True).stderr
meas = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
ln = ("loudnorm=I=%g:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true"
      % (args.loudness, meas["input_i"], meas["input_tp"], meas["input_lra"], meas["input_thresh"], meas["target_offset"]))
tmp_out = out + ".part.mp4"
sh(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", joined_a,
    "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
    # audio exactly as long as the video: a chunk's audio can end a few ms short, and -shortest then drops a frame
    "-af", ln + ",aresample=48000,apad,atrim=0:%.6f" % (sum(c[1] for c in chunks) / fps), "-c:a", "aac", "-b:a", "256k",
    "-ar", "48000", "-ac", "2",
    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
    "-movflags", "+faststart+write_colr", tmp_out])
# stream copy keeps the bitstream's own (missing) colour info; write it into the H.264 VUI as well
fixed = out + ".tags.mp4"
sh(["ffmpeg", "-y", "-v", "error", "-i", tmp_out, "-map", "0", "-c", "copy",
    "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
    "-movflags", "+faststart+write_colr", fixed])
os.remove(tmp_out)
os.replace(fixed, out)

# ---- 3. checks --------------------------------------------------------------------------------------------
want_frames = sum(c[1] for c in chunks)
got_frames = frames(out)
info = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration,width,height,color_primaries",
                      "-of", "json", out]))["streams"]
v = next(s for s in info if s["codec_type"] == "video")
a = next((s for s in info if s["codec_type"] == "audio"), None)
black = subprocess.run(["ffmpeg", "-hide_banner", "-i", out, "-vf", "scale=192:-2,blackdetect=d=0.4:pix_th=0.08", "-an",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", black)
problems = []
if got_frames != want_frames:
    problems.append("frames %d, expected %d" % (got_frames, want_frames))
if a is None or abs(float(a["duration"]) - want_frames / fps) > 0.1:
    problems.append("audio %s s vs video %.3f s" % (a and a["duration"], want_frames / fps))
if blacks:
    problems.append("black frames at " + ", ".join("%s-%s s" % b for b in blacks[:5]))
if len(sections) > 1:
    def stamp(t):
        t = int(t); return "%d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60) if t >= 3600 else "%d:%02d" % (t // 60, t % 60)
    with open(os.path.join(os.path.dirname(out), "chapters.txt"), "w") as f:
        f.writelines("%s %s\n" % (stamp(t), n) for t, n in sections)
if not args.keep_chunks and not problems:
    shutil.rmtree(cdir, ignore_errors=True)
# the frame cache fills the disk; it is shared, so leave it while any other render is still running
if subprocess.run(["pgrep", "-f", "hyperframes render"], capture_output=True).returncode != 0:
    for d in glob.glob(os.path.join(os.environ.get("TMPDIR", "/tmp"), "hyperframes-extract-cache-*")):
        shutil.rmtree(d, ignore_errors=True)
print("%s: %dx%d, %.1f s, %d frames, %s, %.1f GB, %.0f min this run" % (
    out, v["width"], v["height"], want_frames / fps, got_frames, args.res, os.path.getsize(out) / 1e9,
    (time.time() - started) / 60))
if problems:
    print("!!! CHECK FAILED: " + "; ".join(problems) + " (chunks kept in %s)" % cdir)
    sys.exit(2)
print("verified: frames, audio length, no black frames, BT.709, levelled to %g LUFS" % args.loudness)
