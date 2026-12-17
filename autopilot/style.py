import copy
import json
from pathlib import Path

# One folder per editing style (ad, organic), each with style.json, STYLE.md and LEARNINGS.md.
STYLES = Path(__file__).resolve().parent.parent / "styles"


def merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_style(override=None, name="ad"):
    return merge(json.loads((STYLES / name / "style.json").read_text()), override)
