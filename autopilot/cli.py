"""Pipeline steps the scheduled Claude session runs. Every command prints JSON.

Video Autopilot has one folder per editing style (Ad editing style, Organic editing style, YouTube
editing style), each with its own 1-Raw, 2-Review, 3-Approved, 4-Posted and Examples. Commands work
out the style from where the item is; `status` tags every item with its `style`.

The youtube style is long-form (16:9, YouTube only): `edit-raw` only downloads and transcribes, the
edit itself is made with the youtube-edit skill into WORK/edited.mp4 (its storyboards and cut lists in
WORK/plan/, kept in the review folder as plan.zip), and `revise --edited FILE` swaps in a new render.

  status                          what's waiting in each Drive folder, for every style
  edit-raw ID                     download a raw video (or a 1-Raw folder: video + its b-roll and
                                  screenshots -> WORK/assets) and edit it -> work dir
  to-review ID WORK               upload the edit + caption to 2-Review/<name>/ (a folder moves there whole)
  revise FOLDER_ID [--style-override JSON] [--overlays FILE] [--cuts FILE]
                                  re-edit from the folder's raw file, clear Feedback
  revise FOLDER_ID --edited FILE  (youtube) replace the review video with a new render of WORK
  get-plan FOLDER_ID WORK         download the folder's plan (overlays.json, cuts.json, words.json) to
                                  edit before `revise` (get-overlays is the old name)
  set-caption FOLDER_ID TEXT_FILE  replace the folder's Caption doc
  approve FOLDER_ID               move a review folder to 3-Approved
  post FOLDER_ID [FOLDER_ID...]  schedule approved folders (one per day from tomorrow), move to 4-Posted
  examples STYLE OUT_DIR          download everything in that style's Examples/
  transcribe MEDIA OUT_JSON       word-level transcript [{text, start, end}] (youtube cut stage)
  library                         list the B-roll Library: every clip, its length, description, last uses
  library-preview [NAME...]       contact sheets of clips (default: ones not described yet) to describe
                                  them in broll_catalog.json
"""
import argparse
import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from autopilot import drive, schedule
from autopilot.edit import edit, probe
from autopilot.style import load_style, merge

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text())
ROOT_FOLDER = CFG["folders"]["root"]
STYLES = CFG["folders"]["styles"]  # style name -> its folder ids (raw, review, approved, posted, examples)
WORK = ROOT / "work"
EDIT_PREFIX = "EDIT - "
LIBRARY = CFG["folders"].get("broll_library")  # Video Autopilot → B-roll Library: only ever copied from
CATALOG = ROOT / "broll_catalog.json"  # what each library clip shows, and which videos used it
LIBRARY_CACHE = WORK / "broll-library"
# Each video's own plan, kept in its review folder so revisions start from it: graphics, retake cuts,
# and the transcript the cuts' word numbers refer to.
PLAN_FILES = ("overlays.json", "cuts.json", "words.json", "parts.json", "plan.zip")  # plan.zip: youtube


def slug(name):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", Path(name).stem).strip("-")[:60] or "video"


def is_media(f):
    return f["mimeType"].startswith(("video/", "image/")) and not f["name"].startswith(EDIT_PREFIX)


def main_video(files, raw_id=None):
    """The talking footage in a folder: the one we recorded, else one named raw/main, else the longest."""
    vids = [f for f in files if is_media(f) and f["mimeType"].startswith("video/")]
    if raw_id:
        return next((f for f in vids if f["id"] == raw_id), None)
    named = [f for f in vids if re.search(r"(^|[^a-z])(raw|main)([^a-z]|$)", f["name"].lower())]
    length = lambda f: (int(f.get("videoMediaMetadata", {}).get("durationMillis", 0)), int(f.get("size", 0)))
    return max(named or vids, key=length, default=None)


def folder_parts(folder_id):
    files = drive.children(folder_id)
    by = lambda pred: next((f for f in files if pred(f)), None)
    raw = main_video(files, (drive.get(folder_id).get("appProperties") or {}).get("raw_id"))
    return {
        "edit": by(lambda f: f["name"].startswith(EDIT_PREFIX)),
        "raw": raw,
        # Only b-roll and screenshots the user put in this video's folder are ever used.
        "assets": [f for f in files if is_media(f) and f is not raw],
        "caption": by(lambda f: f["name"] == "Caption"),
        "feedback": by(lambda f: f["name"] == "Feedback"),
        "plan": {n: by(lambda f, n=n: f["name"] == n) for n in PLAN_FILES},
        "override": by(lambda f: f["name"] == "style-override.json"),
    }


def wants_library_broll(name):
    """A video named with "broll" (e.g. "IMG_8400 broll") gets 2-3 clips from the B-roll Library."""
    return bool(re.search(r"b-?roll", name, re.I))


def wants_4k(name):
    """youtube: HD (1080p) unless the video's name says 4K (e.g. "Pricing talk 4K"); Feedback can ask for it later."""
    return bool(re.search(r"(?<![a-z0-9])4k(?![a-z0-9])", name, re.I))


def catalog():
    return json.loads(CATALOG.read_text()) if CATALOG.exists() else {"clips": {}}


def library_clips():
    if not LIBRARY:
        return []
    return [f for f in drive.children(LIBRARY) if f["mimeType"].startswith("video/")]


def library_copy(clip, dst):
    """Copy a library clip to dst, through a local cache. The clip stays in the library."""
    LIBRARY_CACHE.mkdir(parents=True, exist_ok=True)
    cached = LIBRARY_CACHE / (clip["id"] + Path(clip["name"]).suffix)
    if not cached.exists():
        drive.download(clip["id"], cached)
    shutil.copy(cached, dst)
    return dst


def library():
    cat, out = catalog()["clips"], []
    for f in library_clips():
        c = cat.get(f["id"], {})
        out.append({"name": f["name"], "id": f["id"],
                    "seconds": round(int(f.get("videoMediaMetadata", {}).get("durationMillis", 0)) / 1000, 1),
                    "description": c.get("description", ""), "used": c.get("used", [])[-3:]})
    return {"clips": out, "undescribed": [c["name"] for c in out if not c["description"]]}


def library_preview(names=None):
    """Contact sheets (8 frames) of library clips, for writing their descriptions."""
    cat = catalog()["clips"]
    clips = [f for f in library_clips()
             if (f["name"] in names if names else not cat.get(f["id"], {}).get("description"))]
    previews = LIBRARY_CACHE / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    got = []
    for f in clips:
        src = library_copy(f, previews / ("clip" + Path(f["name"]).suffix))
        seconds = probe(src)[0]
        sheet = previews / (Path(f["name"]).stem + ".png")
        step = max(seconds / 8, 0.1)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf",
                        f"fps=1/{step:.3f},scale=240:-2,tile=8x1", "-frames:v", "1", str(sheet)], check=True)
        src.unlink()
        got.append({"name": f["name"], "id": f["id"], "seconds": round(seconds, 1), "sheet": str(sheet)})
    return {"previews": got}


def record_library_use(work, video):
    """Note in broll_catalog.json which library clips this video used, to spread clips around."""
    plan = Path(work) / "overlays.json"
    if not plan.exists() or not LIBRARY:
        return
    used = {o["asset"] for o in json.loads(plan.read_text())["overlays"] if o.get("type") == "broll"}
    by_name = {f["name"]: f for f in library_clips() if f["name"] in used}
    if not by_name:
        return
    cat = catalog()
    for name, f in by_name.items():
        c = cat["clips"].setdefault(f["id"], {"name": name, "description": "", "used": []})
        if video not in c["used"]:
            c["used"].append(video)
    CATALOG.write_text(json.dumps(cat, indent=2, ensure_ascii=False))


def is_longform(style):
    return bool(load_style(None, style).get("longform"))


def pack_plan(work):
    """youtube: WORK/plan/ (storyboards, cut lists, assembly.json...) -> WORK/plan.zip for the review folder."""
    plan = Path(work) / "plan"
    if plan.is_dir() and any(plan.iterdir()):
        shutil.make_archive(str(Path(work) / "plan"), "zip", plan)


def unpack_plan(work):
    z = Path(work) / "plan.zip"
    if z.exists():
        shutil.unpack_archive(str(z), str(Path(work) / "plan"), "zip")


def style_of(item_id):
    """Which editing style an item belongs to, from the style folder it sits in."""
    parents = set(drive.get(item_id, "parents")["parents"])
    for name, f in STYLES.items():
        if parents & {f["raw"], f["review"], f["approved"], f["posted"], f["examples"]}:
            return name
    raise SystemExit(f"{item_id} is not in any style's folders")


def work_dir(style, name):
    return WORK / style / slug(name)


def status():
    raw, review, approved = [], [], []
    for style, F in STYLES.items():
        for d in drive.children(F["review"], drive.FOLDER):
            fb = folder_parts(d["id"])["feedback"]
            text = drive.read_doc(fb["id"]) if fb else ""
            review.append({"id": d["id"], "name": d["name"], "style": style, "link": d["webViewLink"],
                           "feedback": text})
        for f in drive.children(F["raw"]):
            if f["mimeType"] == drive.FOLDER:
                parts = folder_parts(f["id"])
                raw.append({"id": f["id"], "name": f["name"], "style": style, "kind": "folder",
                            "main_video": parts["raw"]["name"] if parts["raw"] else None,
                            "assets": [x["name"] for x in parts["assets"]]})
            elif f["mimeType"].startswith("video/"):
                raw.append({"id": f["id"], "name": f["name"], "style": style, "kind": "video"})
            if raw and raw[-1]["id"] == f["id"]:
                raw[-1]["library_broll"] = wants_library_broll(f["name"])
                raw[-1]["longform"] = is_longform(style)
                if raw[-1]["longform"]:
                    raw[-1]["resolution"] = "4k" if wants_4k(f["name"]) else "1080p"
        approved += [{"id": d["id"], "name": d["name"], "style": style}
                     for d in drive.children(F["approved"], drive.FOLDER)]
    return {"auto_post": CFG["auto_post"], "raw": raw, "review": review, "approved": approved}


def edit_raw(item_id, override=None):
    """Edit a raw video, or a folder holding the raw video plus its own b-roll and screenshots."""
    meta = drive.get(item_id, "name, mimeType")
    style = style_of(item_id)
    if load_style(name=style).get("learned") is False:
        raise SystemExit(f"the {style} style hasn't been learned yet: add 3-5 example videos to its Drive "
                         f"Examples folder and run study-examples first (styles/{style}/STYLE.md)")
    work = work_dir(style, meta["name"])
    work.mkdir(parents=True, exist_ok=True)
    adir = work / "assets"
    if adir.exists():
        shutil.rmtree(adir)
    adir.mkdir()
    if meta["mimeType"] == drive.FOLDER:
        parts = folder_parts(item_id)
        if not parts["raw"]:
            raise SystemExit(f"no video in folder {meta['name']!r}")
        raw, media = parts["raw"], [parts["raw"]] + parts["assets"]
        known = (drive.get(item_id).get("appProperties") or {}).get("raw_id")
        if not known and not re.search(r"raw|main", raw["name"].lower()):
            # Drive may not know a fresh upload's length yet: measure, take the longest, and
            # remember the pick so later runs agree.
            vids = [f for f in media if f["mimeType"].startswith("video/")]
            for f in vids:
                drive.download(f["id"], adir / f["name"])
            raw = max(vids, key=lambda f: probe(adir / f["name"])[0])
        if not known:
            drive.set_props(item_id, {"raw_id": raw["id"]})
        assets = [f for f in media if f is not raw]
        for f in assets:
            if not (adir / f["name"]).exists():
                drive.download(f["id"], adir / f["name"])
    else:
        raw, assets = {"id": item_id, "name": meta["name"]}, []
    # B-roll Library clips the plan uses are copied in (the library keeps them).
    plan = work / "overlays.json"
    if plan.exists():
        want = {o["asset"] for o in json.loads(plan.read_text())["overlays"] if o.get("asset")}
        for clip in library_clips() if want - {f["name"] for f in assets} else []:
            if clip["name"] in want and not (adir / clip["name"]).exists():
                library_copy(clip, adir / clip["name"])
    order = json.loads((work / "parts.json").read_text())["parts"] if (work / "parts.json").exists() else None
    if order and meta["mimeType"] == drive.FOLDER:
        # Several clips that make one video ("parts.json"): join them in order, then edit as one.
        by_name = {f["name"]: f for f in [raw] + assets}
        missing = [n for n in order if n not in by_name]
        if missing:
            raise SystemExit(f"parts.json names files not in the folder: {missing}")
        for n in order:
            if not (adir / n).exists():
                drive.download(by_name[n]["id"], adir / n)
        src = work / "raw-joined.mp4"
        stamp = work / "raw-joined.json"
        if not src.exists() or not stamp.exists() or json.loads(stamp.read_text()) != order:
            join_clips([adir / n for n in order], src)
            stamp.write_text(json.dumps(order))
        assets = [f for f in assets if f["name"] not in order]
    else:
        src = work / ("raw" + (Path(raw["name"]).suffix or ".mp4"))
        if (adir / raw["name"]).exists():  # downloaded while measuring
            shutil.move(adir / raw["name"], src)
        elif not src.exists():
            drive.download(raw["id"], src)
    if is_longform(style):
        return prepare_longform(src, work, meta["name"], style, assets, adir)
    out, rep = edit(src, work, override, style)
    (work / "style-override.json").write_text(json.dumps(override or {}, indent=1))
    return {"work": str(work), "output": str(out), "name": meta["name"], "style": style,
            "library_broll": wants_library_broll(meta["name"]),
            "assets": [{"name": f["name"], "kind": "broll" if f["mimeType"].startswith("video/") else "proof",
                        "path": str(adir / f["name"])} for f in assets],
            "transcript": (work / "transcript.txt").read_text().strip(),
            **{k: v for k, v in rep.items() if k != "style"}}


def prepare_longform(src, work, name, style, assets, adir):
    """youtube: the footage and its word-level transcript, ready for the youtube-edit skill's cut stage."""
    from autopilot.edit import cached_transcript
    duration, has_audio = probe(src)
    words = cached_transcript(src, work, load_style(None, style)["whisper_model"]) if has_audio else []
    (work / "transcript-raw.json").write_text(json.dumps(words))
    (work / "plan").mkdir(exist_ok=True)
    return {"work": str(work), "source": str(src), "name": name, "style": style, "longform": True,
            "seconds": round(duration, 2), "transcript_json": str(work / "transcript-raw.json"),
            "output_expected": str(work / "edited.mp4"),
            "resolution": "4k" if wants_4k(name) else "1080p",
            "assets": [{"name": f["name"], "kind": "broll" if f["mimeType"].startswith("video/") else "proof",
                        "path": str(adir / f["name"])} for f in assets],
            "transcript": " ".join(w["text"] for w in words)}


def transcribe_file(media, out_json):
    from autopilot.edit import transcribe
    out = Path(out_json)
    out.parent.mkdir(parents=True, exist_ok=True)
    words = transcribe(Path(media), out.parent, "small")
    out.write_text(json.dumps(words))
    return {"words": len(words), "out": str(out)}


def display_size(path):
    """Width and height a video plays at (phones store portrait video as landscape + a rotation tag)."""
    info = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height:stream_side_data=rotation", "-of", "json", str(path)],
        check=True, capture_output=True, text=True).stdout)["streams"][0]
    rot = next((abs(int(d.get("rotation", 0))) for d in info.get("side_data_list", []) if "rotation" in d), 0)
    w, h = info["width"], info["height"]
    return (h, w) if rot % 180 == 90 else (w, h)


def join_clips(clips, dst):
    """One video from several clips, in order, at the first clip's size."""
    w, h = display_size(clips[0])
    inputs, chain, cat = [], [], ""
    for i, c in enumerate(clips):
        inputs += ["-i", str(c)]
        chain.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
                     f"setsar=1,fps=30[v{i}]")
        chain.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]")
        cat += f"[v{i}][a{i}]"
    chain.append(f"{cat}concat=n={len(clips)}:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(chain),
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                    "-c:a", "aac", "-b:a", "256k", str(dst)], check=True)


def caption_text(work):
    p = Path(work) / "caption.txt"
    return p.read_text().strip() if p.exists() else ""


def to_review(item_id, work):
    work = Path(work)
    meta = drive.get(item_id, "name, mimeType, webViewLink")
    F = STYLES[style_of(item_id)]
    if meta["mimeType"] == drive.FOLDER:  # the folder itself becomes the review folder
        folder = {"id": item_id, "webViewLink": meta["webViewLink"]}
        raw_id = folder_parts(item_id)["raw"]["id"]
        drive.move(item_id, F["review"])
    else:
        folder = drive.make_folder(Path(meta["name"]).stem, F["review"])
        raw_id = item_id
        drive.move(item_id, folder["id"])
    drive.set_props(folder["id"], {"raw_id": raw_id})
    drive.upload(work / "edited.mp4", folder["id"], EDIT_PREFIX + Path(meta["name"]).stem + ".mp4")
    drive.write_doc("Caption", folder["id"], caption_text(work), description=caption_text(work))
    drive.write_doc("Feedback", folder["id"], "")
    pack_plan(work)
    for name in PLAN_FILES:
        if (work / name).exists():
            drive.upload(work / name, folder["id"], mime="application/zip" if name.endswith(".zip") else "application/json")
    ov = work / "style-override.json"
    if ov.exists() and json.loads(ov.read_text()):  # this video's own fixes, kept for revisions
        drive.upload(work / "style-override.json", folder["id"], mime="application/json")
    record_library_use(work, Path(meta["name"]).stem)
    return {"folder_id": folder["id"], "link": folder["webViewLink"]}


def get_plan(folder_id, work):
    """Put the review folder's plan files in WORK so they can be edited before `revise`."""
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    got = {}
    for name, f in folder_parts(folder_id)["plan"].items():
        if f:
            drive.download(f["id"], work / name)
        got[name] = str(work / name) if f else None
    unpack_plan(work)
    if got.get("plan.zip"):
        got["plan"] = str(work / "plan")
    return got


def revise_longform(folder_id, edited):
    """youtube: the new render (made with the youtube-edit skill in WORK) replaces the review video."""
    if not edited or not Path(edited).is_file():
        raise SystemExit("youtube videos are re-rendered with the youtube-edit skill: pass --edited <new render>")
    parts = folder_parts(folder_id)
    name = drive.get(folder_id, "name")["name"]
    work = work_dir("youtube", name)
    pack_plan(work)
    for fname, f in parts["plan"].items():
        if (work / fname).exists() and fname in ("plan.zip", "words.json"):
            if f:
                drive.replace(f["id"], work / fname, mime="application/json" if fname.endswith(".json") else "application/zip")
            else:
                drive.upload(work / fname, folder_id, mime="application/json" if fname.endswith(".json") else "application/zip")
    drive.replace(parts["edit"]["id"], edited)
    revisions = int(drive.get(folder_id).get("appProperties", {}).get("revisions", 0)) + 1
    drive.set_props(folder_id, {"revisions": str(revisions)})
    if parts["feedback"]:
        drive.write_doc("Feedback", folder_id, "", parts["feedback"]["id"])
    return {"folder_id": folder_id, "revisions": revisions, "seconds": round(probe(Path(edited))[0], 2)}


def revise(folder_id, override=None, overlays=None, cuts=None, clip_order=None, edited=None):
    if is_longform(style_of(folder_id)):
        return revise_longform(folder_id, edited)
    parts = folder_parts(folder_id)
    work = work_dir(style_of(folder_id), drive.get(folder_id, "name")["name"])
    work.mkdir(parents=True, exist_ok=True)
    new = {"overlays.json": overlays, "cuts.json": cuts, "parts.json": clip_order}
    if clip_order:  # new footage: the old transcript and the cuts that point into it no longer fit
        # (new cuts come with a transcript of the joined clips already in WORK, so keep that one).
        for name in ("words.json", "cuts.json"):
            if parts["plan"][name]:
                drive.svc().files().update(fileId=parts["plan"][name]["id"], body={"trashed": True}).execute()
                parts["plan"][name] = None
            if not cuts:
                (work / name).unlink(missing_ok=True)
    for name, f in parts["plan"].items():
        if new.get(name):  # a new plan file replaces the one in Drive
            if Path(new[name]).resolve() != (work / name).resolve():
                shutil.copy(new[name], work / name)
            if f:
                drive.replace(f["id"], work / name, mime="application/json")
            else:
                drive.upload(work / name, folder_id, mime="application/json")
        elif f:
            drive.download(f["id"], work / name)
    # Keep this video's earlier fixes (rotation, caption position...) and add the new ones.
    if parts["override"]:
        drive.download(parts["override"]["id"], work / "style-override.json")
        override = merge(json.loads((work / "style-override.json").read_text()), override)
    res = edit_raw(folder_id, override)
    if (work / "words.json").exists() and not parts["plan"]["words.json"]:
        drive.upload(work / "words.json", folder_id, mime="application/json")
    if override:
        if parts["override"]:
            drive.replace(parts["override"]["id"], work / "style-override.json", mime="application/json")
        else:
            drive.upload(work / "style-override.json", folder_id, mime="application/json")
    drive.replace(parts["edit"]["id"], res["output"])
    record_library_use(work, drive.get(folder_id, "name")["name"])
    revisions = int(drive.get(folder_id).get("appProperties", {}).get("revisions", 0)) + 1
    drive.set_props(folder_id, {"revisions": str(revisions)})
    if parts["feedback"]:
        drive.write_doc("Feedback", folder_id, "", parts["feedback"]["id"])
    return {**res, "folder_id": folder_id, "revisions": revisions}


def set_caption(folder_id, text_file):
    parts = folder_parts(folder_id)
    text = Path(text_file).read_text().strip()
    drive.write_doc("Caption", folder_id, text, parts["caption"]["id"] if parts["caption"] else None,
                    description=text)
    return {"caption": text}


def approve(folder_id):
    drive.move(folder_id, STYLES[style_of(folder_id)]["approved"])
    return {"approved": folder_id}


def schedule_doc():
    return next((f for f in drive.children(ROOT_FOLDER, drive.DOC) if f["name"] == "Posting schedule"), None)


def post(folder_ids):
    """Schedule a batch of approved folders, one per day from tomorrow, then move them to 4-Posted.

    Every style shares the one "Posting schedule", so ad and organic videos never share a slot. A
    style with a `schedule_lane` (youtube) books its own lane in that doc ("[YouTube] name"), so a
    long-form video and a Short can go out the same day."""
    from autopilot.post import publish
    sc = CFG["schedule"]
    doc = schedule_doc()
    booked = schedule.parse(drive.read_doc(doc["id"]) if doc else "")
    names = [drive.svc().files().get(fileId=f, fields="name").execute()["name"] for f in folder_ids]
    styles = [style_of(f) for f in folder_ids]
    lanes = [load_style(None, s).get("schedule_lane", "") for s in styles]
    lane_of = lambda n: n[1:n.index("]")] if n.startswith("[") and "]" in n else ""
    today = datetime.now(ZoneInfo(sc["timezone"])).date()
    slots_for = {}
    for lane in dict.fromkeys(lanes):
        idx = [i for i, l in enumerate(lanes) if l == lane]
        tagged = [f"[{lane}] {names[i]}" if lane else names[i] for i in idx]
        mine = [b for b in booked if lane_of(b[2]) == lane]
        lane_slots = load_style(None, styles[idx[0]]).get("slots", sc["slots"])  # youtube: 3 PM first
        got = schedule.assign(tagged, mine, today, lane_slots)
        booked[:] = [b for b in booked if lane_of(b[2]) != lane] + mine
        for i, tag, slot in zip(idx, tagged, got):
            slots_for[i] = (tag, slot)
    results = []
    for i, (folder_id, name) in enumerate(zip(folder_ids, names)):
        tag, (day, slot) = slots_for[i]
        when = schedule.to_datetime(day, slot, sc["timezone"])
        try:
            style = styles[i]
            parts = folder_parts(folder_id)
            work = WORK / ("post-" + folder_id)
            work.mkdir(parents=True, exist_ok=True)
            video = drive.download(parts["edit"]["id"], work / "final.mp4")
            caption = drive.read_doc(parts["caption"]["id"]) if parts["caption"] else ""
            original = drive.get(parts["caption"]["id"]).get("description", "") if parts["caption"] else ""
            revisions = int(drive.get(folder_id).get("appProperties", {}).get("revisions", 0))
            if is_longform(style):  # YouTube video: first Caption line = title, the rest = description
                lines = caption.strip().splitlines()
                title, desc = (lines[0].strip()[:100] if lines else name), "\n".join(lines[1:]).strip()
                result = publish(video, desc, load_style(None, style)["platforms"], title=title, when=when)
            else:
                result = publish(video, caption, load_style(None, style)["platforms"], when=when)
        except Exception as e:  # leave it in 3-Approved; free the slot for the next run
            booked[:] = [b for b in booked if b[2] != tag or (b[0], b[1]) != (day, slot)]
            results.append({"folder": name, "error": str(e)})
            continue
        drive.write_doc("Post result", folder_id,
                        f"Scheduled for {when:%a %b %d, %I:%M %p} ET\n\n" + json.dumps(result, indent=2))
        drive.move(folder_id, STYLES[style]["posted"])
        results.append({"folder": name, "style": style, "scheduled_for": when.isoformat(), "result": result,
                        # What the user changed before approving, for LEARNINGS.md
                        "revisions": revisions,
                        "caption_edited": caption.strip() != original.strip(),
                        "caption_original": original, "caption_final": caption})
    drive.write_doc("Posting schedule", ROOT_FOLDER, schedule.render(booked), doc["id"] if doc else None)
    return {"scheduled": results}


def examples(style, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    got = []
    for f in drive.children(STYLES[style]["examples"]):
        if f["mimeType"].startswith("video/"):
            got.append(str(drive.download(f["id"], out / f["name"])))
        elif f["mimeType"] == drive.DOC:
            (out / (f["name"] + ".txt")).write_text(drive.read_doc(f["id"]))
            got.append(str(out / (f["name"] + ".txt")))
    return {"files": got}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    p = sub.add_parser("edit-raw"); p.add_argument("item_id"); p.add_argument("--style-override")
    p = sub.add_parser("to-review"); p.add_argument("item_id"); p.add_argument("work")
    p = sub.add_parser("revise"); p.add_argument("folder_id"); p.add_argument("--style-override")
    p.add_argument("--overlays", help="new overlays.json for this video (default: keep the folder's)")
    p.add_argument("--cuts", help="new cuts.json (retakes to remove) for this video")
    p.add_argument("--parts", help='new parts.json, {"parts": [file names in order]}: clips joined into one video')
    p.add_argument("--edited", help="youtube: the new render that replaces the review video")
    for name in ("get-plan", "get-overlays"):
        p = sub.add_parser(name); p.add_argument("folder_id"); p.add_argument("work")
    p = sub.add_parser("set-caption"); p.add_argument("folder_id"); p.add_argument("text_file")
    p = sub.add_parser("approve"); p.add_argument("folder_id")
    p = sub.add_parser("post"); p.add_argument("folder_ids", nargs="+")
    p = sub.add_parser("examples"); p.add_argument("style", choices=list(STYLES)); p.add_argument("out_dir")
    sub.add_parser("library")
    p = sub.add_parser("transcribe"); p.add_argument("media"); p.add_argument("out_json")
    p = sub.add_parser("library-preview"); p.add_argument("names", nargs="*")
    a = ap.parse_args()
    ov = json.loads(a.style_override) if getattr(a, "style_override", None) else None
    result = {
        "status": lambda: status(),
        "edit-raw": lambda: edit_raw(a.item_id, ov),
        "to-review": lambda: to_review(a.item_id, a.work),
        "revise": lambda: revise(a.folder_id, ov, a.overlays, a.cuts, a.parts, a.edited),
        "get-plan": lambda: get_plan(a.folder_id, a.work),
        "get-overlays": lambda: get_plan(a.folder_id, a.work),
        "set-caption": lambda: set_caption(a.folder_id, a.text_file),
        "approve": lambda: approve(a.folder_id),
        "post": lambda: post(a.folder_ids),
        "examples": lambda: examples(a.style, a.out_dir),
        "library": lambda: library(),
        "transcribe": lambda: transcribe_file(a.media, a.out_json),
        "library-preview": lambda: library_preview(a.names),
    }[a.cmd]()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
