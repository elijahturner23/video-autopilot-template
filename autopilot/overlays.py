"""Pop-up graphics, b-roll and proof screenshots laid over the edit.

Claude writes WORK/overlays.json after the first edit; `edit` renders it on the next run.
Every overlay is pinned to something said, by a phrase from WORK/timeline.json:

{"overlays": [
  {"type": "icons", "at": "coordinating crews", "items": [
      {"icon": "users", "label": "Crews"}, {"icon": "calendar", "label": "Schedules", "at": "schedules"}]},
  {"type": "checklist", "title": "Your plan", "at": "first visit", "items": [
      {"text": "What you need", "at": "what you need"}, {"text": "What you want", "at": "what you want"}]},
  {"type": "stat", "value": "500+", "label": "Clients helped", "at": "500 people"},
  {"type": "proof", "asset": "kevin-feb-revenue.png", "label": "February revenue", "at": "96,000"},
  {"type": "heading", "text": "3 ways to get clients on Instagram", "background": "white"},
  {"type": "broll", "asset": "deck-job.mp4", "at": "job sites", "duration": 2.5, "from": 3, "mode": "full"},
  {"type": "pills", "at": "roofing", "items": [{"text": "Roofing", "icon": "house"}, {"text": "Siding", "at": "siding"}]},
  {"type": "chip", "text": "Slow season is a choice", "em": [3], "at": "slow season"},
  {"type": "bars", "title": "Cost per lead", "at": "Facebook", "rows": [
      {"label": "Google", "value": 120, "text": "$120", "at": "Google"},
      {"label": "Facebook", "value": 35, "text": "$35", "at": "Facebook", "hi": true}]},
  {"type": "steps", "at": "first", "items": [
      {"text": "Run ads", "icon": "megaphone"}, {"text": "Book calls", "icon": "phone", "at": "book"},
      {"text": "Close jobs", "icon": "hammer", "at": "close"}]},
  {"type": "zoom", "at": "look at this", "scale": 1.2},
  {"type": "zoom", "kind": "creep", "at": "the reason", "until": "every time", "scale": 1.1}
]}

Animated graphics (style.json `graphics.animated`, on by default; from the youtube-edit skill, re-laid
out for 9:16): every card rises in over 0.4s and leaves over 0.35s, and each item lands on its own
word (icons and pills rise in, checklist boxes fill and their check draws, stat numbers count up in
full digits, bars grow, steps light one by one). `pills` are short labels (1-3 words, an optional
icon, `"tone": "risk"` for a warning in red with an x). `chip` is a punchline: one short phrase, the
`em` word indexes in the accent colour. `bars` compares 2-3 sizes (`hi` marks the one that matters;
the longest fills 80% of the track). `steps` are 2-4 steps joined by arrows, each lighting on its word.

Zooms move the camera, not a card: `punch` (default) pushes in to `scale` (1.15-1.25) in 0.32s on
the word; `creep` pushes slowly across `at`..`until` (1.08-1.12). A zoom never carries across a jump
cut: it snaps back at the next cut, or eases back over 0.4s after `until`/`duration` (default: the
end of the phrase + 1.5s). `origin_y` (0-1, default 0.15) is the anchor height; keep it near the top
so the head is never cropped. When the speaker says "zoom" a punch is added on that word by itself
(`graphics.auto_zoom_words`), unless the plan sets `"auto_zoom": false`.

A heading is a title box near the top of the frame, above the speaker's head. It stays up the whole
video unless it has `at`/`until`/`duration`. `background` is "white" (black letters) or "black" (white
letters); `y` moves it (pixels from the top, default 330).

B-roll clips can play back to back: `"follows": true` (instead of `at`) starts a clip the moment the
previous `broll` clip in the list ends.

Timing: starts at the first word of `at`; ends at the last word of `until`, else after `duration`
seconds (default 2.5, or 1.5s after the last item for icons/checklists). Item `at`s tick or pop
each item in; items without one appear 0.3s apart. `occurrence: 2` picks a later match of `at`.
Assets are the b-roll and screenshots the user put in this video's own Drive folder (the CLI
downloads them to WORK/assets). Nothing else can be used.
Captions sit just below the speaker's face, so cards never go over it: a card goes below the
captions when it fits there, otherwise above the speaker's head (under the heading, if there is
one). `"position": "below"` or `"top"` forces one; `"above"` (just above the captions) can cover
the face, so use it only when the speaker is small in the frame.

Search icons: python -m autopilot.overlays icons money calendar
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
ICONS = ROOT / "assets" / "icons"
SAFE_BOTTOM = 300  # TikTok/Reels UI covers roughly the bottom 300px
TOP_Y = 260        # top of the "above the head" zone, clear of the app's top bar
TOP_MAX_H = 380    # tallest card that fits above a head in a close-up
POP = 0.18         # seconds for the slide-and-fade in/out
BROLL_SECONDS = (2.0, 4.0)  # each b-roll cutaway runs 2-4s (the user's rule)
ENTER, EXIT = 0.4, 0.35     # animated cards: soft ease-out in, ease-in out (youtube-edit motion rules)
LEAD = 0.1                  # an item lands a beat before its word
PUNCH = 0.32                # punch-in zoom time
RELEASE = 0.4               # zoom back to 100% when no cut comes first
CARD_TYPES = ("icons", "checklist", "stat", "heading", "proof", "pills", "chip", "bars", "steps")


def norm(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


class Timeline:
    def __init__(self, words):
        self.words, self.text, self.owner = words, "", []
        for i, w in enumerate(words):
            n = norm(w["text"])
            self.text += n
            self.owner += [i] * len(n)

    def find(self, phrase, after=0.0, occurrence=1):
        target = norm(phrase)
        if not target:
            raise ValueError(f"empty phrase: {phrase!r}")
        pos, seen = 0, 0
        while (pos := self.text.find(target, pos)) >= 0:
            first, last = self.owner[pos], self.owner[pos + len(target) - 1]
            starts_word = pos == 0 or self.owner[pos - 1] != first
            if starts_word and self.words[first]["start"] >= after - 0.05:
                seen += 1
                if seen == occurrence:
                    return self.words[first]["start"], self.words[last]["end"]
            pos += 1
        raise ValueError(f"phrase not found in timeline.json: {phrase!r}")


def icon_svg(name, size, color):
    nodes = icon_nodes().get(name)
    if nodes is None:
        raise ValueError(f"unknown icon {name!r}; try: {', '.join(search_icons(name)[:8])}")
    body = "".join(f"<{tag} " + " ".join(f'{k}="{html.escape(str(v))}"' for k, v in attrs.items()) + "/>"
                   for tag, attrs in nodes)
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


_nodes = None


def icon_nodes():
    global _nodes
    if _nodes is None:
        _nodes = json.loads((ICONS / "lucide-nodes.json").read_text())
    return _nodes


def search_icons(*queries):
    tags = json.loads((ICONS / "lucide-tags.json").read_text())
    qs = [q.lower() for q in queries]
    score = lambda n: sum(3 * (q in n) + any(q in t for t in tags.get(n, [])) for q in qs)
    return [n for n in sorted(icon_nodes(), key=lambda n: (-score(n), n)) if score(n)]


def page(body, accent, max_h, dur=None):
    """A card as HTML. With `dur`, it carries the animation runtime (window.seek)."""
    e = html.escape
    script = RUNTIME % {"dur": dur, "enter": ENTER, "exit": EXIT} if dur else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
:root {{ --accent: {e(accent)}; }}
@font-face {{ font-family: Anton; src: url('file://{FONTS / "Anton-Regular.ttf"}'); }}
@font-face {{ font-family: Inter; src: url('file://{FONTS / "Inter.ttf"}'); font-weight: 100 900; }}
html, body {{ margin: 0; background: transparent; }}
body {{ width: 1080px; display: flex; justify-content: center; font-family: Inter; color: #fff; }}
#card {{ padding: 40px; display: inline-flex; flex-direction: column; align-items: center; }}
.panel {{ background: rgba(16,16,18,.9); border: 2px solid rgba(255,255,255,.14); border-radius: 36px;
          box-shadow: 0 18px 50px rgba(0,0,0,.5); padding: 30px 40px; }}
.title {{ font-family: Anton; font-size: 46px; text-transform: uppercase; color: {e(accent)};
          margin-bottom: 12px; letter-spacing: 1px; }}
.label {{ font-weight: 800; text-transform: uppercase; letter-spacing: 1px; text-shadow: 0 3px 12px rgba(0,0,0,.8); }}
.hide {{ visibility: hidden; }}
.icons {{ display: flex; gap: 34px; }}
.icon {{ display: flex; flex-direction: column; align-items: center; gap: 16px; width: 200px; }}
.tile {{ width: 180px; height: 180px; border-radius: 40px; display: flex; align-items: center; justify-content: center;
         background: linear-gradient(160deg, {e(accent)}, color-mix(in srgb, {e(accent)} 70%, #000));
         box-shadow: 0 0 40px color-mix(in srgb, {e(accent)} 55%, transparent), 0 14px 30px rgba(0,0,0,.5); }}
.icon .label {{ font-size: 30px; text-align: center; }}
.row {{ display: flex; align-items: center; gap: 26px; padding: 14px 0; font-size: 42px; font-weight: 800; }}
.box {{ width: 56px; height: 56px; border-radius: 50%; border: 4px solid rgba(255,255,255,.5); box-sizing: border-box;
        display: flex; align-items: center; justify-content: center; flex: none; }}
.box.on {{ background: {e(accent)}; border-color: {e(accent)}; }}
.row.off span {{ opacity: .55; }}
.stat {{ font-family: Anton; font-size: 170px; line-height: 1; color: {e(accent)};
         text-shadow: 0 0 40px color-mix(in srgb, {e(accent)} 60%, transparent), 0 8px 24px rgba(0,0,0,.6); }}
.stat + .label {{ font-size: 44px; margin-top: 10px; }}
.proof {{ max-width: 860px; max-height: {max_h}px; border-radius: 26px; border: 6px solid #fff;
          box-shadow: 0 20px 60px rgba(0,0,0,.6); display: block; }}
.heading {{ font-family: Anton; font-size: 78px; line-height: 1.1; text-transform: uppercase; text-align: center;
           max-width: 940px; padding: 22px 38px; border-radius: 18px; box-shadow: 0 10px 30px rgba(0,0,0,.45); }}
.heading.light {{ background: #fff; color: #111; }}
.heading.dark {{ background: #111; color: #fff; }}
.pill {{ background: {e(accent)}; color: #111; font-weight: 900; font-size: 32px; text-transform: uppercase;
         padding: 10px 26px; border-radius: 40px; margin-bottom: 18px; }}
.pills {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 22px; max-width: 980px; }}
.tag {{ display: flex; align-items: center; gap: 16px; background: rgba(16,16,18,.9); border: 3px solid rgba(255,255,255,.16);
        border-radius: 60px; padding: 16px 34px 16px 18px; font-size: 44px; font-weight: 800; text-transform: uppercase;
        box-shadow: 0 14px 36px rgba(0,0,0,.5); }}
.tag .dot {{ width: 64px; height: 64px; border-radius: 50%; background: {e(accent)}; display: flex; align-items: center;
             justify-content: center; flex: none; }}
.tag.plain {{ padding-left: 34px; }}
.tag.risk {{ border-color: #FF4D4D; }} .tag.risk .dot {{ background: #FF4D4D; }}
.chip {{ background: rgba(16,16,18,.9); border-radius: 22px; padding: 22px 40px; font-family: Anton; font-size: 84px;
         line-height: 1.1; text-transform: uppercase; text-align: center; max-width: 940px; box-shadow: 0 14px 40px rgba(0,0,0,.5); }}
.chip .em {{ color: {e(accent)}; }}
.bars {{ width: 900px; }}
.bar-row {{ display: flex; align-items: center; gap: 22px; margin-top: 18px; }}
.bar-row .name {{ width: 250px; font-size: 38px; font-weight: 800; text-transform: uppercase; text-align: right; flex: none; }}
.track {{ flex: 1; height: 64px; position: relative; }}
.fill {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: 14px; background: #fff; transform-origin: 0 50%;
         display: flex; align-items: center; justify-content: flex-end; }}
.bar-row.hi .fill {{ background: {e(accent)}; box-shadow: 0 0 30px color-mix(in srgb, {e(accent)} 55%, transparent); }}
.val {{ position: absolute; top: 50%; translate: 0 -50%; font-family: Anton; font-size: 48px; padding-left: 16px; white-space: nowrap; }}
.steps {{ display: flex; align-items: center; gap: 10px; }}
.step {{ width: 220px; display: flex; flex-direction: column; align-items: center; gap: 14px; }}
.node {{ width: 150px; height: 150px; border-radius: 36px; background: rgba(16,16,18,.92); border: 4px solid rgba(255,255,255,.25);
         display: flex; align-items: center; justify-content: center; box-shadow: 0 14px 30px rgba(0,0,0,.5); }}
.step .label {{ font-size: 34px; text-align: center; }}
.arrow {{ width: 44px; height: 6px; border-radius: 3px; background: rgba(255,255,255,.3); position: relative; margin-bottom: 70px; }}
.arrow i {{ position: absolute; inset: 0; border-radius: 3px; background: {e(accent)}; transform-origin: 0 50%; }}
.check path {{ stroke-dasharray: 1; }}
</style></head><body><div id="card"><div id="inner">{body}</div></div>{script}</body></html>"""


# The animation runtime: seek(t) sets every element from the time alone, so any frame renders the
# same however it is reached. Our own tiny tween code, no animation library to download.
RUNTIME = """<script>
const clamp = (x) => Math.max(0, Math.min(1, x));
const E = { out2: (x) => 1 - (1 - x) ** 2, in2: (x) => x * x, inout: (x) => 0.5 - 0.5 * Math.cos(Math.PI * x) };
const prog = (t, t0, d, ease) => (ease || E.out2)(clamp((t - t0) / d));
const fmtNum = (v, dec) => v.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
window.DUR = %(dur)f;
window.addEventListener('load', () => {
  // Counters get the width of their final text, so the card never changes size while counting.
  document.querySelectorAll('[data-fx=count]').forEach((el) => {
    el.textContent = el.dataset.final; el.style.display = 'inline-block';
    el.style.minWidth = el.getBoundingClientRect().width + 'px'; el.style.textAlign = 'center';
  });
});
window.seek = (t) => {
  const inner = document.getElementById('inner');
  const a = prog(t, 0, %(enter)f), b = prog(t, DUR - %(exit)f, %(exit)f, E.in2);
  inner.style.opacity = a * (1 - b);
  inner.style.transform = `translateY(${30 * (1 - a) - 16 * b}px)`;
  document.querySelectorAll('[data-fx]').forEach((el) => {
    const at = parseFloat(el.dataset.at || '0'), fx = el.dataset.fx;
    if (fx === 'rise') { const p = prog(t, at, 0.4); el.style.opacity = p; el.style.transform = `translateY(${26 * (1 - p)}px)`; }
    else if (fx === 'pop') { const p = prog(t, at, 0.32); el.style.opacity = p; el.style.transform = `scale(${0.86 + 0.14 * p})`; }
    else if (fx === 'tick') {
      const p = prog(t, at, 0.2), q = prog(t, at + 0.08, 0.3, E.inout);
      const box = el.querySelector('.box'); box.style.background = p ? getComputedStyle(box).getPropertyValue('--accent') : 'transparent';
      box.style.opacity = 1; box.style.borderColor = p > 0.5 ? box.style.background : '';
      box.style.transform = `scale(${1 + 0.12 * Math.sin(Math.PI * p)})`;
      el.querySelector('.check path').style.strokeDashoffset = 1 - q;
      el.querySelector('span').style.opacity = 0.55 + 0.45 * p;
    }
    else if (fx === 'count') {
      const p = prog(t, at, 1.2), to = parseFloat(el.dataset.to), dec = parseInt(el.dataset.dec || '0');
      el.textContent = el.dataset.prefix + fmtNum(p >= 1 ? to : Math.floor(to * p * 10 ** dec) / 10 ** dec, dec) + el.dataset.suffix;
    }
    else if (fx === 'bar') { const p = prog(t, at, 0.75); el.style.transform = `scaleX(${p})`;
      const v = el.parentElement.querySelector('.val'); v.style.opacity = prog(t, at + 0.45, 0.3); v.style.left = el.style.width; }
    else if (fx === 'light') { const p = prog(t, at, 0.3); el.style.opacity = 0.35 + 0.65 * p;
      const n = el.querySelector('.node'); n.style.borderColor = p > 0.5 ? 'var(--accent)' : '';
      n.style.boxShadow = p > 0.5 ? '0 0 34px color-mix(in srgb, var(--accent) 60%%, transparent), 0 14px 30px rgba(0,0,0,.5)' : ''; }
    else if (fx === 'wire') { el.style.transform = `scaleX(${prog(t, at - 0.35, 0.35, E.inout)})`; }
    else if (fx === 'drift') { el.style.transform = `scale(${1 + 0.035 * clamp(t / DUR)})`; }
  });
};
</script>"""


def icons_body(items, shown, accent):
    return '<div class="icons">' + "".join(
        f'<div class="icon{"" if i < shown else " hide"}"><div class="tile">{icon_svg(it["icon"], 110, "#111")}</div>'
        f'<div class="label">{html.escape(it.get("label", ""))}</div></div>'
        for i, it in enumerate(items)) + "</div>"


def checklist_body(o, ticked, accent):
    rows = "".join(
        f'<div class="row{"" if i < ticked else " off"}"><div class="box{" on" if i < ticked else ""}">'
        f'{icon_svg("check", 40, "#111") if i < ticked else ""}</div><span>{html.escape(it["text"])}</span></div>'
        for i, it in enumerate(o["items"]))
    title = f'<div class="title">{html.escape(o["title"])}</div>' if o.get("title") else ""
    return f'<div class="panel">{title}{rows}</div>'


CHECK_SVG = ('<svg class="check" width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="3" '
             'stroke-linecap="round" stroke-linejoin="round"><path pathLength="1" d="M20 6 9 17l-5-5"/></svg>')


def split_number(value):
    """'$20,000' -> ('$', 20000.0, '', 0); '500+' -> ('', 500.0, '+', 0). None if there is no number."""
    m = re.match(r"^(\D*?)(\d[\d,]*(?:\.\d+)?)(.*)$", str(value))
    if not m:
        return None
    num = m.group(2).replace(",", "")
    return m.group(1), float(num), m.group(3), len(num.split(".")[1]) if "." in num else 0


def anim_body(o, rel, accent, asset):
    """The final layout of an animated card; data-fx/data-at say how and when (seconds into the
    card) each part arrives. `rel` holds each item's time."""
    e, kind, items = html.escape, o["type"], o.get("items", [])
    at = lambda i: f' data-at="{max(0.0, rel[i] - LEAD):.3f}"'
    if kind == "icons":
        return '<div class="icons">' + "".join(
            f'<div class="icon" data-fx="rise"{at(i)}><div class="tile">{icon_svg(it["icon"], 110, "#111")}</div>'
            f'<div class="label">{e(it.get("label", ""))}</div></div>' for i, it in enumerate(items)) + "</div>"
    if kind == "checklist":
        rows = "".join(f'<div class="row" data-fx="tick"{at(i)}><div class="box">{CHECK_SVG}</div>'
                       f'<span>{e(it["text"])}</span></div>' for i, it in enumerate(items))
        title = f'<div class="title">{e(o["title"])}</div>' if o.get("title") else ""
        return f'<div class="panel">{title}{rows}</div>'
    if kind == "stat":
        n = split_number(o["value"])
        value = (f'<span data-fx="count" data-at="0.15" data-prefix="{e(n[0])}" data-to="{n[1]}" data-suffix="{e(n[2])}" '
                 f'data-dec="{n[3]}" data-final="{e(str(o["value"]))}">{e(n[0])}0{e(n[2])}</span>') if n else e(o["value"])
        label = f'<div class="label" data-fx="rise" data-at="0.5">{e(o["label"])}</div>' if o.get("label") else ""
        return f'<div class="stat">{value}</div>{label}'
    if kind == "heading":
        dark = o.get("background", "white") == "white"
        return f'<div class="heading {"light" if dark else "dark"}">{e(o["text"])}</div>'
    if kind == "proof":
        pill = f'<div class="pill">{e(o["label"])}</div>' if o.get("label") else ""
        big = f' style="max-width:{int(o["max_width"])}px"' if o.get("max_width") else ""
        return f'{pill}<img class="proof" data-fx="drift"{big} src="file://{asset(o["asset"])}">'
    if kind == "pills":
        def tag(i, it):
            it = it if isinstance(it, dict) else {"text": it}
            icon = it.get("icon") or ("x" if it.get("tone") == "risk" else None)
            dot = f'<div class="dot">{icon_svg(icon, 40, "#111")}</div>' if icon else ""
            cls = " risk" if it.get("tone") == "risk" else "" if icon else " plain"
            return f'<div class="tag{cls}" data-fx="rise"{at(i)}>{dot}<span>{e(it["text"])}</span></div>'
        return '<div class="pills">' + "".join(tag(i, it) for i, it in enumerate(items)) + "</div>"
    if kind == "chip":
        words = o["text"].split()
        em = set(o.get("em", []))
        text = " ".join(f'<span class="em">{e(w)}</span>' if i in em else e(w) for i, w in enumerate(words))
        return f'<div class="chip" data-fx="pop" data-at="0">{text}</div>'
    if kind == "bars":
        top = max(r["value"] for r in o["rows"]) or 1
        rows = "".join(
            f'<div class="bar-row{" hi" if r.get("hi") else ""}"><div class="name">{e(r["label"])}</div><div class="track">'
            f'<div class="fill" data-fx="bar"{at(i)} style="width:{80 * r["value"] / top:.1f}%"></div>'
            f'<div class="val">{e(r.get("text", str(r["value"])))}</div></div></div>' for i, r in enumerate(o["rows"]))
        title = f'<div class="title">{e(o["title"])}</div>' if o.get("title") else ""
        return f'<div class="panel bars">{title}{rows}</div>'
    if kind == "steps":
        parts = []
        for i, it in enumerate(items):
            if i:
                parts.append(f'<div class="arrow"><i data-fx="wire"{at(i)}></i></div>')
            icon = icon_svg(it["icon"], 84, "#fff") if it.get("icon") else f'<span class="stat" style="font-size:80px">{i + 1}</span>'
            parts.append(f'<div class="step" data-fx="light"{at(i)}><div class="node">{icon}</div>'
                         f'<div class="label">{e(it["text"])}</div></div>')
        return '<div class="steps">' + "".join(parts) + "</div>"
    raise ValueError(f"unknown overlay type: {kind}")


def zoom_filter(zooms, W, H):
    """ffmpeg filter that moves the camera for the zoom events (None when there are none).
    Each event: start, end, scale, kind (punch|creep), release (0 = snap back on a cut), origin_y."""
    if not zooms:
        return None
    terms = []
    for z in zooms:
        s, e, k, r = z["start"], z["end"], z["scale"] - 1, z["release"]
        if z["kind"] == "creep":
            ramp = f"(0.5-0.5*cos(PI*min(1,(t-{s:.3f})/{max(e - s, 0.1):.3f})))"
        else:
            ramp = f"(1-pow(1-min(1,(t-{s:.3f})/{PUNCH}),2))"
        terms.append(f"between(t,{s:.3f},{e:.3f})*{k:.4f}*{ramp}")
        if r:
            terms.append(f"gt(t,{e:.3f})*lt(t,{e + r:.3f})*{k:.4f}*(0.5+0.5*cos(PI*(t-{e:.3f})/{r:.3f}))")
    zexpr = "1+" + "+".join(terms)
    oy = zooms[0].get("origin_y", 0.15)
    return (f"scale=w='2*trunc({W}*({zexpr})/2)':h='2*trunc({H}*({zexpr})/2)':eval=frame:flags=bicubic,"
            f"crop={W}:{H}:x='(iw-{W})/2':y='(ih-{H})*{oy}',setsar=1")


def build(plan, timeline_words, work, style, assets_dir, cut_times=()):
    """Turn the plan into layers for edit.finish(): timed PNGs, animated cards (PNG frame
    sequences), b-roll clips and zooms. `cut_times` are the jump cuts on the edited timeline."""
    o_style, c = style["output"], style["captions"]
    W, H, fps = o_style["width"], o_style["height"], o_style["fps"]
    accent = c["highlight_color"]
    tl = Timeline(timeline_words)
    length = timeline_words[-1]["end"] if timeline_words else 0
    cap_bottom = H * (1 - c["position_from_bottom"])
    cap_top = cap_bottom - 2.3 * c["size"]
    below_h = H - SAFE_BOTTOM - (cap_bottom + 30)
    snap = lambda t: round(t * fps) / fps
    out_dir = work / "overlays"
    out_dir.mkdir(exist_ok=True)
    jobs, layers, zooms = [], [], []
    g = style.get("graphics", {})
    animated = g.get("animated", True)
    plan_items = list(plan.get("overlays", []))
    if plan.get("auto_zoom", True):  # "say zoom -> zoom": a punch on the word unless the plan has one there
        for word in g.get("auto_zoom_words", []):
            k = 1
            while True:
                try:
                    t0 = tl.find(word, occurrence=k)[0]
                except ValueError:
                    break
                k += 1
                planned = [z for z in plan_items if z["type"] == "zoom" and z.get("at")
                           and abs(tl.find(z["at"], occurrence=z.get("occurrence", 1))[0] - t0) < 1.5]
                if not planned:
                    plan_items.append({"type": "zoom", "at": word, "occurrence": k - 1, "auto": True})

    def asset(name):
        p = Path(assets_dir) / name
        if not p.is_file():
            raise ValueError(f"asset not found: {name} (looked in {assets_dir})")
        return p

    prev_broll_end = None
    last_card = None
    for n, o in enumerate(plan_items):
        if o["type"] == "heading" and not o.get("at"):
            start = 0.0
        elif o.get("follows"):  # b-roll played back to back: starts as the previous clip ends
            if prev_broll_end is None:
                raise ValueError(f"overlay {n} follows a b-roll clip, but none comes before it")
            start = prev_broll_end
        else:
            start, _ = tl.find(o["at"], occurrence=o.get("occurrence", 1))
        items = [it if isinstance(it, dict) else {"text": it} for it in o.get("items", o.get("rows", []))]
        item_times = []
        for i, it in enumerate(items):
            t = tl.find(it["at"], after=start)[0] if it.get("at") else start + 0.3 * i
            item_times.append(max(t, item_times[-1] if item_times else start))
        if o.get("until"):
            end = tl.find(o["until"], after=start)[1]
        elif o.get("duration"):
            end = start + o["duration"]
        elif o["type"] == "heading":
            end = length  # a heading stays up for the whole video unless `until`/`duration` is set
        elif item_times:
            end = item_times[-1] + 1.5
        else:
            end = start + 2.5
        start, end = snap(start), snap(min(end, length))
        if end - start < 0.3:
            raise ValueError(f"overlay {n} ({o['type']} at {o['at']!r}) is too short")
        position = o.get("position", "auto")

        if o["type"] == "broll":
            lo, hi = BROLL_SECONDS
            end = snap(min(max(end, start + lo), start + hi, length))
            prev_broll_end = end
            layers.append({"type": "video", "path": str(asset(o["asset"])), "from": o.get("from", 0),
                           "start": start, "end": end, "mode": o.get("mode", "full")})
            continue

        if o["type"] == "zoom":
            phrase_end = tl.find(o["at"], occurrence=o.get("occurrence", 1))[1]
            if not (o.get("until") or o.get("duration")):
                end = snap(min(phrase_end + 1.5, length))
            cut = next((c for c in cut_times if start + 0.05 < c < end + RELEASE), None)
            kind = o.get("kind", "punch")
            zooms.append({"start": start, "end": min(end, cut) if cut else end, "release": 0 if cut else RELEASE,
                          "scale": o.get("scale", 1.1 if kind == "creep" else 1.2), "kind": kind,
                          "origin_y": o.get("origin_y", 0.15)})
            continue

        if o["type"] != "heading":
            if last_card and last_card[0] == o["type"] and o["type"] not in ("proof",):
                print(f"WARN overlay {n}: a second {o['type']} in a row; vary the graphics", file=sys.stderr)
            if last_card and start < last_card[1]:
                print(f"WARN overlay {n} starts before the previous card has gone (one card at a time)", file=sys.stderr)
            last_card = (o["type"], end)

        max_h = int({"above": cap_top - 200, "below": below_h}.get(position, max(below_h, TOP_MAX_H)) - 150)
        if o.get("max_height"):
            max_h = int(o["max_height"])
        if animated and o["type"] in CARD_TYPES:
            dur = end - start
            rel = [t - start for t in item_times]
            hp, frames = out_dir / f"{n:02d}.html", out_dir / f"{n:02d}"
            hp.write_text(page(anim_body(o, rel, accent, asset), accent, max_h, dur))
            jobs.append({"html": str(hp), "frames": str(frames), "fps": fps, "duration": dur})
            layers.append({"type": "anim", "path": str(frames), "start": start, "end": end,
                           "position": "heading" if o["type"] == "heading" else position,
                           "heading_y": o.get("y", 330)})
            continue

        # One PNG per state (icons popping in one by one, boxes ticking), all the same size.
        if o["type"] == "icons":
            states = [(snap(t), icons_body(items, k + 1, accent)) for k, t in enumerate(item_times)]
        elif o["type"] == "checklist":
            states = [(start, checklist_body(o, 0, accent))] + \
                     [(snap(t), checklist_body(o, k + 1, accent)) for k, t in enumerate(item_times)]
        elif o["type"] == "stat":
            states = [(start, f'<div class="stat">{html.escape(o["value"])}</div>'
                              + (f'<div class="label">{html.escape(o["label"])}</div>' if o.get("label") else ""))]
        elif o["type"] == "heading":
            dark = o.get("background", "white") == "white"  # white box -> black letters, and vice versa
            states = [(start, f'<div class="heading {"light" if dark else "dark"}">{html.escape(o["text"])}</div>')]
        elif o["type"] == "proof":
            path = asset(o["asset"])
            pill = f'<div class="pill">{html.escape(o["label"])}</div>' if o.get("label") else ""
            big = f' style="max-width:{int(o["max_width"])}px"' if o.get("max_width") else ""
            states = [(start, f'{pill}<img class="proof"{big} src="file://{path}">')]
        elif o["type"] in CARD_TYPES:
            states = [(start, anim_body(o, [0.0] * len(items), accent, asset))]
        else:
            raise ValueError(f"unknown overlay type: {o['type']}")
        states = [(max(t, start), body) for t, body in states if t < end]
        # A state replaced in the same frame would get `-t 0`, which ffmpeg reads as "forever".
        states = [s for i, s in enumerate(states)
                  if i + 1 == len(states) or states[i + 1][0] - s[0] > 0.5 / fps]
        for k, (t, body) in enumerate(states):
            hp, png = out_dir / f"{n:02d}-{k}.html", out_dir / f"{n:02d}-{k}.png"
            hp.write_text(page(body, accent, max_h))
            jobs.append({"html": str(hp), "out": str(png)})
            t_end = states[k + 1][0] if k + 1 < len(states) else end
            layers.append({"type": "image", "path": str(png), "start": t, "end": t_end,
                           "fade_in": k == 0, "fade_out": k == len(states) - 1,
                           "position": "heading" if o["type"] == "heading" else position,
                           "heading_y": o.get("y", 330)})

    if jobs:
        spec = out_dir / "jobs.json"
        spec.write_text(json.dumps(jobs))
        res = subprocess.run(["node", str(ROOT / "autopilot" / "render_cards.js"), str(spec)],
                             check=True, capture_output=True, text=True)
        sizes = {r["out"]: r for r in json.loads(res.stdout)}
        images = [L for L in layers if L["type"] in ("image", "anim")]
        # 40px around each card is transparent padding (room for its shadow).
        heading_bottom = max((L["heading_y"] + sizes[L["path"]]["height"] - 40
                              for L in images if L["position"] == "heading"), default=None)
        top_y = heading_bottom + 20 if heading_bottom else TOP_Y
        for L in images:
            r = sizes[L["path"]]
            L["x"] = (W - r["width"]) // 2
            pos, heading_y = L.pop("position"), L.pop("heading_y")
            if pos == "auto":
                pos = "below" if r["height"] - 80 <= below_h else "top"
            L["y"] = {"heading": heading_y, "top": top_y - 40, "above": int(cap_top - r["height"] + 20),
                      "below": int(cap_bottom - 10)}[pos]
    return layers + [{"type": "zoom", **z} for z in zooms]


def filters(layers, first_input, base="v0"):
    """ffmpeg inputs and filter chain that put the layers over [base]. Returns (inputs, chain, out_label)."""
    inputs, chain, cur = [], [], base
    layers = [L for L in layers if L["type"] != "zoom"]  # zooms move the camera: see zoom_filter
    for i, L in enumerate(layers):
        idx, d = first_input + i, L["end"] - L["start"]
        nxt = f"ov{i}"
        if L["type"] == "anim":  # an animated card: its own PNG frames, entrance and exit included
            inputs += ["-framerate", "30", "-i", str(Path(L["path"]) / "%04d.png")]
            chain.append(f"[{idx}:v]format=rgba,setpts=PTS-STARTPTS+{L['start']:.3f}/TB[l{i}]")
            chain.append(f"[{cur}][l{i}]overlay=x={L['x']}:y={L['y']}:eof_action=pass[{nxt}]")
        elif L["type"] == "video":
            inputs += ["-ss", f"{L['from']:.3f}", "-t", f"{d:.3f}", "-i", L["path"]]
            if L["mode"] == "card":
                fit, pos = "scale=820:-2,pad=iw+16:ih+16:8:8:white", "(main_w-overlay_w)/2:(main_h-overlay_h)/2"
            else:
                fit, pos = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", "0:0"
            chain.append(f"[{idx}:v]{fit},setsar=1,fps=30,setpts=PTS-STARTPTS+{L['start']:.3f}/TB[l{i}]")
            chain.append(f"[{cur}][l{i}]overlay={pos}:eof_action=pass[{nxt}]")
        else:
            inputs += ["-loop", "1", "-framerate", "30", "-t", f"{d:.3f}", "-i", L["path"]]
            fades = ""
            if L["fade_in"]:
                fades += f",fade=t=in:st=0:d={POP}:alpha=1"
            if L["fade_out"]:
                fades += f",fade=t=out:st={max(0, d - POP):.3f}:d={POP}:alpha=1"
            chain.append(f"[{idx}:v]format=rgba{fades},setpts=PTS-STARTPTS+{L['start']:.3f}/TB[l{i}]")
            s = L["start"]
            y = f"{L['y']}+if(lt(t-{s:.3f},{POP}),50*(1-(t-{s:.3f})/{POP}),0)" if L["fade_in"] else str(L["y"])
            chain.append(f"[{cur}][l{i}]overlay=x={L['x']}:y='{y}':eof_action=pass[{nxt}]")
        cur = nxt
    return inputs, chain, cur


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "icons":
        print("\n".join(search_icons(*sys.argv[2:])[:30]))
    else:
        print(__doc__)
