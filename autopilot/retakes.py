"""Cutting retakes: when the speaker flubs a line and says it again, keep only the last take.

Deciding what is a retake needs judgment ("you need more visibility, you need more business" is
on purpose; "I started out. I started out as..." is not), so the pipeline decides per video and
writes WORK/cuts.json:

  {"drop": [[12, 19], [40, 44]], "note": "earlier takes of the intro and the CTA"}

Each pair is a range of word numbers (inclusive) from WORK/words.json, as listed by
`python -m autopilot.retakes WORK` (`12:word`). That listing writes `12~word` for words a simple repeated-phrase check
thinks are earlier takes: a hint to check, not an answer. Without cuts.json, that check is used on
its own only if the style sets `cuts.remove_retakes`.
"""
import json
import sys
from pathlib import Path


def _norm(w):
    return "".join(c for c in w["text"].lower() if c.isalnum() or c == "'")


def suggest(words):
    """Indexes of words that look like an earlier take: a run of 2+ words said again shortly after."""
    toks = [_norm(w) for w in words]
    drop, i = set(), 0
    while i < len(words):
        hit = None
        for n in range(min(10, (len(words) - i) // 2 + 1), 1, -1):
            for j in range(i + n, min(i + n + (14 if n >= 3 else 4), len(words) - n + 1)):
                if toks[i:i + n] == toks[j:j + n] and any(toks[i:i + n]) \
                        and words[j]["start"] - words[i + n - 1]["end"] < 15:
                    hit = j
                    break
            if hit:
                break
        if hit:
            drop.update(range(i, hit))
            i = hit
        else:
            i += 1
    return drop


def apply(words, cuts_file, cuts_style):
    """The words left after removing retakes: the video's cuts.json, else the automatic check if on."""
    if Path(cuts_file).exists():
        drop = set()
        for a, b in json.loads(Path(cuts_file).read_text()).get("drop", []):
            drop.update(range(a, b + 1))
    elif cuts_style.get("remove_retakes"):
        drop = suggest(words)
    else:
        return words
    # Mark the words next to each cut so the editor cuts tight there (see edit.keep_segments).
    return [{**w, "cut_before": i - 1 in drop, "cut_after": i + 1 in drop}
            for i, w in enumerate(words) if i not in drop]


def listing(words, drop_marks=()):
    """The transcript as numbered words (`17:word`), a new line at every pause; `~` marks a
    suggested earlier take."""
    lines, cur, prev = [], [], 0.0
    for i, w in enumerate(words):
        gap = w["start"] - prev
        if cur and gap > 0.6:
            lines.append(" ".join(cur) + f"   [pause {gap:.1f}s]")
            cur = []
        cur.append(f"{i}{'~' if i in drop_marks else ':'}{w['text']}")
        prev = w["end"]
    if cur:
        lines.append(" ".join(cur))
    return "\n".join(lines)


if __name__ == "__main__":
    work = Path(sys.argv[1])
    words = json.loads((work / "words.json").read_text())["words"]
    print(listing(words, suggest(words)))
