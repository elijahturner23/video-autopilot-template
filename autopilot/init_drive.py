"""One-time setup: build the Video Autopilot folder tree in the owner's Google Drive and write the
folder ids into config.json. Safe to re-run: folders that already exist (same name, same parent) are
reused, never duplicated.

  python -m autopilot.init_drive [--email OWNER_EMAIL]
"""
import argparse
import json
from pathlib import Path

from autopilot import drive

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"
STEPS = {"raw": "1-Raw", "review": "2-Review", "approved": "3-Approved", "posted": "4-Posted",
         "examples": "Examples"}


def find_or_make(name, parent):
    q = (f"name = '{name}' and mimeType = '{drive.FOLDER}' and trashed = false"
         + (f" and '{parent}' in parents" if parent else " and 'root' in parents"))
    hit = drive.svc().files().list(q=q, fields="files(id)", pageSize=1).execute().get("files")
    if hit:
        return hit[0]["id"]
    body = {"name": name, "mimeType": drive.FOLDER}
    if parent:
        body["parents"] = [parent]
    return drive.svc().files().create(body=body, fields="id").execute()["id"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--email", help="where run summaries are emailed (config.json notify_email)")
    a = ap.parse_args()
    cfg = json.loads(CONFIG.read_text())
    f = cfg["folders"]
    f["root"] = find_or_make("Video Autopilot", None)
    for style in f["styles"].values():
        style["id"] = find_or_make(style["name"], f["root"])
        for key, name in STEPS.items():
            style[key] = find_or_make(name, style["id"])
    f["broll_library"] = find_or_make("B-roll Library", f["root"])
    if a.email:
        cfg["notify_email"] = a.email
    CONFIG.write_text(json.dumps(cfg, indent=2) + "\n")
    print(json.dumps({"root": f"https://drive.google.com/drive/folders/{f['root']}",
                      "styles": {k: v["name"] for k, v in f["styles"].items()}}, indent=2))


if __name__ == "__main__":
    main()
