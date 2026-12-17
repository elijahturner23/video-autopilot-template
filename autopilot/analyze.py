"""Break an example video into things Claude can study: stats, cut timing, frame sheets, transcript.

Usage: python -m autopilot.analyze VIDEO OUT_DIR
Writes OUT_DIR/{stats.json, hook.png, sheet.png, transcript.txt}.
"""
import json
import re
import subprocess
import sys
from pathlib import Path


def sh(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def analyze(video, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    info = json.loads(sh(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration:stream=codec_type,width,height,r_frame_rate",
                          "-of", "json", str(video)]).stdout)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    dur = float(info["format"]["duration"])

    # Scene changes = where the editor cut.
    log = sh(["ffmpeg", "-i", str(video), "-vf", "select='gt(scene,0.3)',showinfo",
              "-an", "-f", "null", "-"]).stderr
    cuts = [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", log)]

    loud = sh(["ffmpeg", "-i", str(video), "-af", "ebur128", "-f", "null", "-"]).stderr
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)

    # First 3 seconds (the hook), 6 frames; whole video, 16 frames.
    sh(["ffmpeg", "-y", "-v", "error", "-t", "3", "-i", str(video), "-vf",
        "fps=2,scale=240:-2,tile=6x1", "-frames:v", "1", str(out / "hook.png")])
    sh(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf",
        f"fps=16/{dur:.3f},scale=240:-2,tile=8x2", "-frames:v", "1", str(out / "sheet.png")])

    words = []
    try:
        from faster_whisper import WhisperModel
        segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(
            str(video), word_timestamps=True)
        words = [w for s in segs for w in (s.words or [])]
        (out / "transcript.txt").write_text(" ".join(w.word.strip() for w in words))
    except Exception as e:  # transcript is nice to have
        (out / "transcript.txt").write_text(f"(no transcript: {e})")

    stats = {
        "file": Path(video).name, "seconds": round(dur, 1),
        "resolution": f"{v['width']}x{v['height']}",
        "vertical": v["height"] > v["width"],
        "cuts": len(cuts), "avg_shot_seconds": round(dur / (len(cuts) + 1), 2),
        "cut_times": cuts[:60],
        "loudness_lufs": float(lufs[-1]) if lufs else None,
        "words_per_minute": round(len(words) / dur * 60) if words else None,
        "first_words": " ".join(w.word.strip() for w in words[:15]),
    }
    (out / "stats.json").write_text(json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    print(json.dumps(analyze(sys.argv[1], sys.argv[2]), indent=2))
