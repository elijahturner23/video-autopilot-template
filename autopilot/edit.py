"""Turn a raw video into a vertical, captioned, tightly cut short.

Usage: python -m autopilot.edit INPUT.mp4 WORK_DIR [--style-override '{"captions": {"size": 90}}']
Writes WORK_DIR/edited.mp4, transcript.txt, timeline.json (words on the edited timeline) and
edit_report.json. If WORK_DIR/overlays.json exists, its graphics are rendered too (see overlays.py).
"""
import argparse
import json
import subprocess
from pathlib import Path

from autopilot import overlays, retakes
from autopilot.style import load_style

ROOT = Path(__file__).resolve().parent.parent


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
         "-of", "json", str(path)],
        check=True, capture_output=True, text=True).stdout
    info = json.loads(out)
    kinds = {s["codec_type"] for s in info["streams"]}
    return float(info["format"]["duration"]), "audio" in kinds


def transcribe(path, work, model_name):
    from faster_whisper import WhisperModel
    wav = work / "audio.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", str(wav)])
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(wav), word_timestamps=True, vad_filter=True)
    words = [{"text": w.word.strip(), "start": w.start, "end": w.end}
             for s in segments for w in (s.words or []) if w.word.strip()]
    wav.unlink()
    return words


def cached_transcript(src, work, model_name):
    """Transcribe once per source file; re-edits reuse the words."""
    cache = work / "words.json"
    key = {"source": src.name, "size": src.stat().st_size, "model": model_name}
    if cache.exists():
        data = json.loads(cache.read_text())
        if data.get("key") == key:
            return data["words"]
    words = transcribe(src, work, model_name)
    cache.write_text(json.dumps({"key": key, "words": words}))
    return words


def is_filler(word, fillers):
    return word.lower().strip(".,!?") in {f.strip(",") for f in fillers}


def silences(src, work):
    """Pauses in the speech as [start, end] pairs, from a voice detector (Silero, part of
    faster-whisper), cached per source file. Whisper's word times can be off by most of a second at
    the edges, which clips words or lets in the end of a removed one; these are much closer."""
    from faster_whisper.audio import decode_audio
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    cache = work / "silences.json"
    key = {"source": src.name, "size": src.stat().st_size, "v": 3}
    if cache.exists() and json.loads(cache.read_text()).get("key") == key:
        return json.loads(cache.read_text())["silences"]
    audio = decode_audio(str(src), sampling_rate=16000)
    speech = get_speech_timestamps(audio, VadOptions(min_silence_duration_ms=100, speech_pad_ms=0))
    out = [[round(speech[i]["end"] / 16000, 3), round(speech[i + 1]["start"] / 16000, 3)]
           for i in range(len(speech) - 1)]
    cache.write_text(json.dumps({"key": key, "silences": out}))
    return out


def loudness(src):
    """Loudness in dB per 10ms of audio, to find the quietest moment inside a pause."""
    import numpy as np
    from faster_whisper.audio import decode_audio
    x = decode_audio(str(src), sampling_rate=16000)
    n = len(x) // 160
    return 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(axis=1)) + 1e-9)


def quietest(db, a, b):
    """The quietest moment between a and b seconds."""
    i, j = int(a * 100), max(int(a * 100) + 1, int(b * 100))
    return (i + int(db[i:j].argmin())) / 100 if j <= len(db) else a


def snap(segs, quiet, cuts, db=None):
    """Move each cut into the real pause around it, so words aren't clipped and nothing from a
    removed retake leaks in. Each cut keeps `cuts.lead` seconds of the pause before the next word and
    `cuts.tail` after the last one, so speech doesn't start the instant the picture jumps. Where a
    retake was removed, leave a short natural pause (`cuts.join_pause`) between the takes."""
    jp = cuts.get("join_pause", 0.3)
    # The detector notices speech starting ~0.1-0.2s late, so a pause's far edge is not safe: after
    # the kept take stop just past the voice, and put the breathing room before the next take.
    join_tail, join_lead = 0.06, max(0.06, jp - 0.06)
    out = []
    for s, e, join_before, join_after in segs:
        # End: run on to where the voice actually stops (whisper can be ~0.5s early).
        # Before a removed take only trust a pause that starts right at the word's end: one further
        # on can come after the first word of the removed take ("...point. He | knew...").
        reach = 0.15 if join_after else 0.7
        after = min((q for q in quiet if e - 0.1 <= q[0] <= e + reach), key=lambda q: abs(q[0] - e), default=None)
        if after and join_after and db is not None:
            # Before a removed take, cut at the quietest moment in the pause: its edges are only
            # approximate, and just past them is the removed take.
            e = quietest(db, after[0], after[1])
        elif after:
            e = max(after[0], min(after[1] - 0.1, after[0] + (join_tail if join_after else cuts.get("tail", 0.08))))
        else:
            e += 0.06 if join_after else 0.04
        # Start: begin a moment before the voice actually starts. At a retake join, whisper often
        # puts the word's start back in the removed take, so allow the pause to start after it.
        reach = 0.3 if join_before else 0.05
        before = min((q for q in quiet if q[0] <= s + reach and s - 0.6 <= q[1] <= s + 1.0),
                     key=lambda q: abs(q[1] - s), default=None)
        if before and join_before and db is not None:
            # After a removed take, start at the quietest moment in the pause, but leave at most
            # `join_lead` of quiet before the voice comes in.
            s = max(quietest(db, before[0], before[1]), before[1] - join_lead)
        elif before:
            s = min(before[1], max(before[0] + 0.1, before[1] - (join_lead if join_before else cuts.get("lead", 0.06))))
        if out and out[-1][0] < s < out[-1][1]:  # never play the same audio twice
            s = out[-1][1]
        out.append([s, max(e, s + 0.05)])
    return out


def split_quiet(segs, quiet, cuts):
    """Also cut pauses the voice detector hears inside a kept span or at its edges. Whisper
    sometimes stretches a word over a pause (or ends/starts it up to a second into the quiet), so
    `max_pause` and snap() never see it. Keeps `tail` after the voice stops and at least 0.15s
    before it starts again (the detector hears starts late)."""
    tail, lead = cuts.get("tail", 0.08), max(0.15, cuts.get("lead", 0.06))
    out = []
    for s, e in segs:
        for q0, q1 in quiet:
            if q1 <= s or q0 >= e:
                continue
            if q0 <= s:  # pause at the start: begin just before the voice comes in
                s = max(s, min(q1 - lead, e - 0.05))
            elif q1 >= e:  # pause at the end: stop just after the voice stops
                e = min(e, max(q0 + tail, s + 0.05))
            elif (q1 - lead) - (q0 + tail) > cuts["max_pause"]:  # pause in the middle
                out.append([s, q0 + tail])
                s = q1 - lead
        out.append([s, e])
    return out


def keep_segments(words, duration, cuts, max_seconds, quiet=(), db=None):
    """Spans of the source to keep: speech, minus fillers and long pauses."""
    if not cuts["remove_silence"] or not words:
        return [(0.0, min(duration, max_seconds))]
    spoken = [w for w in words
              if not (cuts["remove_fillers"] and is_filler(w["text"], cuts["fillers"]))]
    segs = []  # [start, end, retake cut before, retake cut after]
    for w in spoken:
        # Next to a removed retake: no blind padding (snap() finds the real edge), and never merge
        # across it, or the removed take's audio comes back in.
        s = w["start"] - (0 if w.get("cut_before") else cuts["pad"])
        e = w["end"] + (0 if w.get("cut_after") else cuts["pad"])
        if segs and s - segs[-1][1] <= cuts["max_pause"] and not w.get("cut_before"):
            segs[-1][1], segs[-1][3] = max(segs[-1][1], e), bool(w.get("cut_after"))
        else:
            segs.append([s, e, bool(w.get("cut_before")), bool(w.get("cut_after"))])
    segs = [[max(0.0, s), min(duration, e)] for s, e in snap(segs, quiet, cuts, db)]
    if cuts.get("split_quiet"):
        segs = split_quiet(segs, quiet, cuts)
    out, total = [], 0.0
    for s, e in segs:
        if max_seconds - total < 0.2:  # a sliver left under the cap would encode as a broken file
            break
        e = min(e, s + max_seconds - total)
        out.append((s, e))
        total += e - s
    return out


# Clockwise turns for footage whose orientation tag is wrong (the phone saved it sideways).
ROTATE = {0: "", 90: "transpose=clock,", 180: "hflip,vflip,", 270: "transpose=cclock,"}


def reframe_filter(label_in, label_out, o, mode, zoom, rotate=0):
    W, H = o["width"], o["height"]
    pre = ROTATE[rotate % 360] + (f"crop=iw/{zoom}:ih/{zoom}," if zoom > 1 else "")
    if mode == "crop":
        return (f"[{label_in}]{pre}scale={W}:{H}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H},setsar=1,fps={o['fps']}[{label_out}]")
    return (f"[{label_in}]{pre}split[{label_out}b][{label_out}f];"
            f"[{label_out}b]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=25:2[{label_out}bg];"
            f"[{label_out}f]scale={W}:{H}:force_original_aspect_ratio=decrease[{label_out}fg];"
            f"[{label_out}bg][{label_out}fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={o['fps']}[{label_out}]")


def cut_and_reframe(src, dst, segs, has_audio, style):
    # One ffmpeg run per segment, then a concat of the small files. Trimming every segment
    # out of one decoded 4K stream in a single graph buffers frames until it runs out of memory.
    o, p = style["output"], style["punch_in"]
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "pcm_s16le"]
    parts, inputs, concat_in = [], [], ""
    for i, (s, e) in enumerate(segs):
        zoom = p["zoom"] if p["enabled"] and p["every_n_cuts"] and i % p["every_n_cuts"] == 1 else 1
        seg = dst.with_name(f"{dst.stem}.{i:03d}.mkv")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s:.3f}", "-i", str(src), "-t", f"{e - s:.3f}",
             "-filter_complex", reframe_filter("0:v", "v", o, style["reframe"], zoom, style.get("rotate", 0)),
             "-map", "[v]"] + (["-map", "0:a"] if has_audio else []) + enc + [str(seg)])
        inputs += ["-i", str(seg)]
        concat_in += f"[{i}:v]" + (f"[{i}:a]" if has_audio else "")
    a = 1 if has_audio else 0
    parts.append(f"{concat_in}concat=n={len(segs)}:v=1:a={a}[v]" + ("[a]" if has_audio else ""))
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(parts),
         "-map", "[v]"] + (["-map", "[a]"] if has_audio else []) + enc + [str(dst)])
    for f in inputs[1::2]:
        Path(f).unlink()


def ass_color(hex_rgb):
    h = hex_rgb.lstrip("#")
    return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}".upper()


def edited_timeline(words, segs, style):
    """Word timings moved onto the edited timeline (fillers dropped)."""
    timeline, offset, placed = [], 0.0, set()
    for i, (s, e) in enumerate(segs):
        gap_start = segs[i - 1][1] if i else s
        for n, w in enumerate(words):
            # A word whose start whisper put in a removed pause (split_quiet) shows from the next span.
            starts_here = s <= w["start"] < e or (gap_start <= w["start"] < s < w["end"])
            if starts_here and n not in placed and not (style["cuts"]["remove_fillers"]
                                                         and is_filler(w["text"], style["cuts"]["fillers"])):
                placed.add(n)
                timeline.append({**w, "start": max(w["start"], s) - s + offset,
                                 "end": min(w["end"], e) - s + offset})
        offset += e - s
    return timeline


def write_captions(timeline, path, style):
    c, o = style["captions"], style["output"]
    margin_v = int(o["height"] * c["position_from_bottom"])
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {o['width']}
PlayResY: {o['height']}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{c['font']},{c['size']},{ass_color(c['color'])},{ass_color(c['color'])},{ass_color(c['outline_color'])},&H80000000,{-1 if c['bold'] else 0},0,0,0,100,100,0,0,1,{c['outline']},{c['shadow']},2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    def ts(t):
        t = max(t, 0)
        return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"

    def fmt(text):
        text = text.replace("{", "(").replace("}", ")")
        return text.upper() if c["uppercase"] else text

    hl = ass_color(c["highlight_color"])
    # Soft edge on the outline, so it reads as a glow rather than a hard stroke.
    blur = f"{{\\blur{c['blur']}}}" if c.get("blur") else ""
    n = max(1, c["words_per_line"])
    chunks = [timeline[i:i + n] for i in range(0, len(timeline), n)]
    lines = []
    for ci, chunk in enumerate(chunks):
        chunk_end = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else chunk[-1]["end"] + 0.3
        for wi, w in enumerate(chunk):
            end = chunk[wi + 1]["start"] if wi + 1 < len(chunk) else chunk_end
            text = " ".join(
                (f"{{\\c{hl}}}{fmt(x['text'])}{{\\r}}" if j == wi else fmt(x["text"]))
                for j, x in enumerate(chunk))
            lines.append(f"Dialogue: 0,{ts(w['start'])},{ts(end)},Cap,,0,0,0,,{blur}{text}")
    path.write_text(head + "\n".join(lines) + "\n")


def finish(src, dst, captions, has_audio, style, layers=()):
    a = style["audio"]
    inputs = ["-i", str(src)]
    music = ROOT / a["music_file"] if a.get("music_file") else None
    use_music = has_audio and music and music.is_file()
    o = style["output"]
    zoom = overlays.zoom_filter([L for L in layers if L["type"] == "zoom"], o["width"], o["height"])
    ov_inputs, chain, v = overlays.filters(layers, 2 if use_music else 1, "zoomed" if zoom else "0:v")
    if zoom:
        chain.insert(0, f"[0:v]{zoom}[zoomed]")
    sub = f"subtitles={captions.name}:fontsdir={ROOT / 'assets' / 'fonts'}" if captions else "null"
    chain.append(f"[{v}]{sub}[v]")
    if use_music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        af = (f"[1:a]volume={a['music_volume_db']}dB[m];"
              f"[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I={a['loudness_lufs']}:TP=-1.5[a]")
    else:
        af = f"[0:a]loudnorm=I={a['loudness_lufs']}:TP=-1.5[a]"
    fc = ";".join(chain + ([af] if has_audio else []))
    run(["ffmpeg", "-y", "-v", "error", *inputs, *ov_inputs, "-filter_complex", fc, "-map", "[v]"]
        + (["-map", "[a]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"] if has_audio else [])
        + ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(dst.resolve())],
        cwd=captions.parent if captions else None)


def edit(src, work, override=None, style_name="ad"):
    style = load_style(override, style_name)
    src, work = Path(src).resolve(), Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    duration, has_audio = probe(src)
    words = cached_transcript(src, work, style["whisper_model"]) if has_audio else []
    words = retakes.apply(words, work / "cuts.json", style["cuts"])
    quiet = silences(src, work) if has_audio else []
    db = loudness(src) if has_audio else None
    segs = keep_segments(words, duration, style["cuts"], style["output"]["max_seconds"], quiet, db)
    timeline = edited_timeline(words, segs, style)
    (work / "timeline.json").write_text(json.dumps(
        [{"text": w["text"], "start": round(w["start"], 2), "end": round(w["end"], 2)} for w in timeline]))
    # Overlays are planned after the first edit (they need timeline.json), so check them before cutting.
    plan = work / "overlays.json"
    cut_times = [sum(e - s for s, e in segs[:i]) for i in range(1, len(segs))]
    layers = overlays.build(json.loads(plan.read_text()) if plan.exists() else {}, timeline, work, style,
                            work / "assets", cut_times)
    cut = work / "cut.mkv"
    cut_and_reframe(src, cut, segs, has_audio, style)
    captions = None
    if style["captions"]["enabled"] and timeline:
        captions = work / "captions.ass"
        write_captions(timeline, captions, style)
    out = work / "edited.mp4"
    finish(cut, out, captions, has_audio, style, layers)
    cut.unlink()
    (work / "transcript.txt").write_text(" ".join(w["text"] for w in timeline) + "\n")
    report = {"source_seconds": round(duration, 2),
              "edited_seconds": round(sum(e - s for s, e in segs), 2),
              "cuts": len(segs), "words": len(words), "overlays": len(layers), "style": style}
    (work / "edit_report.json").write_text(json.dumps(report, indent=2))
    return out, report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("work")
    ap.add_argument("--style", default="ad", help="editing style: a folder in styles/")
    ap.add_argument("--style-override", default=None, help="JSON merged over the style's style.json")
    a = ap.parse_args()
    out, rep = edit(a.input, a.work, json.loads(a.style_override) if a.style_override else None, a.style)
    print(json.dumps({"output": str(out), **{k: v for k, v in rep.items() if k != "style"}}))
