"""The Shipped journal: one spread for the star build and a page for each of the others.

Pure drawing (stdlib): scripts/render_hacklog.py reads the hackathon log,
ships.json and the checked commit quotes, then calls spread_svg() and
leaf_svg() here and writes the files to assets/journal/. Nothing here touches
the network or README.md.

It reads like a stop on art3m1s.me: no cards and no frames. The star build gets
a spread: its words stand on the page (the prize line, the name, what it is, a
few facts, one sentence from our own write-up and one of my real commit
messages from the build, with its time and hash), and beside them is its object
in my site's forge, a cut of the site's 3D scene that soaks into the page
(art_scene.py). The other builds get a smaller page each: the object, the
prize, the name, the one-liner and the commit. Gold means won.

Words come from data only: the log, ships.json and the commit itself (checked
against the GitHub API by render_hacklog.py before anything is drawn). Nothing
here writes a sentence about a build.

Files: <slug>-spread.svg (dark), -spread-light.svg, -spread-phone.svg;
<slug>.svg and <slug>-light.svg for a page (276 px wide, shown at that size)
and <slug>-phone.svg (drawn 360 wide; it says it is twice that, so it fills the
column of any phone). Phones get the dark drawing in both themes, so
only the phone files carry their own ground.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime

import art_scene
import ink

SIGNATURE = 'aria-label="journal, '        # in the first 600 chars of every journal SVG

# Three pages sit side by side in 828 px. The column is 846 px from a 1280 px
# window up, but Chrome on Windows keeps 15-17 px for its scrollbar, so a
# 1280 px screen (a 1920 px laptop at 150%) gets a 829 px column; three 282 px
# pages wrapped to two plus one there. A phone gets its own file, as wide as the column.
LEAF_W = 276
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTHS_LONG = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December")
NO_PICTURE = "No picture yet"


# --- data -------------------------------------------------------------------------------------


def get(d: dict, key: str) -> str:
    return str(d.get(key) or "").strip()


def ascii_fold(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")


def drawable(s: str, face: str = "body") -> str:
    """Drop or fold anything the glyph tables cannot draw, so one odd character
    in a hand-typed log can never sink the render."""
    out = []
    for ch in s:
        try:
            ink.check(ch, face)
            out.append(ch)
        except ink.MissingGlyph:
            folded = ascii_fold(ch)
            try:
                ink.check(folded, face)
                out.append(folded)
            except ink.MissingGlyph:
                pass
    return "".join(out)


def won(ship: dict) -> bool:
    return get(ship, "tag").upper() == "WIN"


def award(ship: dict) -> str:
    return get(ship, "award") or ("won" if won(ship) else "shipped")


def year(ship: dict) -> str:
    return get(ship, "date")[:4]


def event_year(ship: dict) -> str:
    """'HackUTD 2024' stays; 'GDSC Solution Challenge' gets its year."""
    event = get(ship, "event")
    return event if re.search(r"(19|20)\d\d$", event) else f"{event} {year(ship)}".strip()


def short_event(ship: dict) -> str:
    return re.sub(r"\s+(19|20)\d\d$", "", get(ship, "event")).strip()


def month(ship: dict, long: bool = False) -> str:
    try:
        d = date.fromisoformat(get(ship, "date"))
    except ValueError:
        return get(ship, "date")
    return f"{(MONTHS_LONG if long else MONTHS)[d.month - 1]} {d.year}"


def one_liner(ship: dict) -> str:
    text = get(ship, "payload").rstrip(".")
    return text[:1].upper() + text[1:] if text else ""


def when(quote: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(get(quote, "when"))
    except ValueError:
        return None


def clock(t: datetime) -> str:
    h = t.hour % 12 or 12
    return f"{h}:{t.minute:02d} {'AM' if t.hour < 12 else 'PM'}"


def attribution(quote: dict, long: bool) -> str:
    """'MY COMMIT AT 5:23 AM, JUN 23 2024  ·  75485B7' (spread) or 'MY COMMIT  ·  NOV 17, 2024'."""
    t = when(quote)
    sha = get(quote, "sha")[:7].upper()
    if not t:
        return f"MY COMMIT  ·  {sha}" if sha else "MY COMMIT"
    day = f"{MONTHS[t.month - 1].upper()} {t.day} {t.year}"
    if long:
        return f"MY COMMIT AT {clock(t)}, {day}" + (f"  ·  {sha}" if sha else "")
    return f"MY COMMIT  ·  {MONTHS[t.month - 1].upper()} {t.day}, {t.year}"


def spoken_when(quote: dict, long: bool) -> str:
    t = when(quote)
    if not t:
        return "My commit"
    day = f"{MONTHS_LONG[t.month - 1]} {t.day}, {t.year}"
    sha = get(quote, "sha")[:7]
    if long:   # the spread prints the short hash too
        return f"My commit {sha} at {clock(t)} on {day}" if sha else f"My commit at {clock(t)} on {day}"
    return f"My commit on {day}"


# --- alt text (the same words the picture shows) ----------------------------------------------


def object_alt(ship: dict) -> list[str]:
    names = art_scene.artifact(get(ship, "slug"))
    return [f"The picture is its object in the forge on my site, the {names[0]} ({names[1]})."] if names else []


def spread_alt(ship: dict) -> str:
    sp = ship.get("spread") or {}
    bits = [f"{get(ship, 'name')}: {award(ship)} at the {short_event(ship)}, {month(ship, long=True)}."]
    if one_liner(ship):
        bits.append(one_liner(ship) + ".")
    for label, value in sp.get("rows", []):
        bits.append(f"{label}: {value}.")
    if get(sp, "words"):
        bits.append(get(sp, "words"))
    quote = ship.get("quote") or {}
    if get(quote, "text"):
        bits.append(f"{spoken_when(quote, True)}: \"{get(quote, 'text')}\".")
    bits += object_alt(ship)
    return " ".join(bits)


def leaf_alt(ship: dict) -> str:
    bits = [f"{get(ship, 'name')}: {award(ship)} at {event_year(ship)}."]
    if one_liner(ship):
        bits.append(one_liner(ship) + ".")
    quote = ship.get("quote") or {}
    if get(quote, "text"):
        bits.append(f"{spoken_when(quote, False)}: \"{get(quote, 'text')}\".")
    bits += object_alt(ship)
    return " ".join(bits)


# --- pieces -----------------------------------------------------------------------------------


def caps(x: float, y: float, s: str, cls: str = "mu", size: float = 12, tracking: float = 0.14,
         anchor: str = "start", extra: str = "") -> str:
    return ink.text(x, y, s, size, "medium", cls, anchor=anchor, tracking=tracking, extra=extra)


def caps_runs(x: float, y: float, parts: list[tuple[str, str]], size: float = 12, tracking: float = 0.14,
              anchor: str = "start") -> tuple[str, float]:
    """Several tracked caps runs on one baseline: (svg, width)."""
    widths = [ink.measure(p, size, "medium", tracking) + (size * tracking if i < len(parts) - 1 else 0)
              for i, (p, _c) in enumerate(parts)]
    total = sum(widths)
    pen = x - total if anchor == "end" else x
    out = []
    for (s, cls), w in zip(parts, widths):
        out.append(caps(pen, y, s, cls, size, tracking))
        pen += w
    return "".join(out), total


def quote_text(s: str) -> str:
    return f"“{s}”"


def whole_quote(ship: dict, lines: list[str]) -> None:
    """A quote is drawn exactly or not at all: a character the glyph tables
    cannot draw, or a quote too long for its place (fit() and wrap() would cut
    it with '...'), raises, so render_hacklog.py keeps the old files."""
    text = quote_text(get(ship.get("quote") or {}, "text"))
    if drawable(text, "display") != text:
        raise ValueError(f"{get(ship, 'name')}: the quote has a character the glyph tables lack "
                         "(re-run generate_glyphs.py)")
    if "".join(lines).replace(" ", "") != text.replace(" ", ""):
        raise ValueError(f"{get(ship, 'name')}: the quote is too long to draw whole here")


# --- the spread -------------------------------------------------------------------------------

NAME_SIZE = 64          # the star's name: the same size as "Bill Zhang", one per screen
SPREAD = {
    "desk": dict(W=ink.W, x0=0, tw=400, top=22, name=NAME_SIZE, line=16, quote=24, words=14, words_lh=20,
                 row_h=28),
    "phone": dict(W=ink.WP, x0=20, tw=ink.WP - 40, top=0, name=46, line=16, quote=20, words=14, words_lh=21,
                  row_h=28),
}


def scene_or_note(name: str, x: float, y: float, w: float, h: float) -> str:
    """The build's picture, or a plain note where a new build has none yet."""
    if art_scene.has(name):
        return art_scene.picture(name, x, y)
    return ink.text(x + w / 2, y + h / 2, NO_PICTURE, 14, "body", "mu", anchor="middle")


def spread_svg(ship: dict, mode: str, phone: bool = False) -> str:
    k = SPREAD["phone" if phone else "desk"]
    W, x0, tw = k["W"], k["x0"], k["tw"]
    x1 = x0 + tw
    kind = "phone" if phone else "desk"
    scene = f"{get(ship, 'slug')}-{kind}"
    pw, ph = art_scene.size(scene) if art_scene.has(scene) else (W if phone else W - tw, 300)
    sp = ship.get("spread") or {}
    # a phone stacks the words under the picture, where its foot has soaked away
    y = ph - 6 if phone else k["top"]
    body: list[str] = []

    # the prize line: gold when it won
    tier = [(drawable(award(ship).upper(), "medium"), "au" if won(ship) else "tx"),
            (f"  ·  {drawable(short_event(ship).upper(), 'medium')}", "mu"),
            (f"  ·  {month(ship).upper()}", "mu")]
    track = 0.12 if not phone else 0.1
    size12 = 12 if not phone else 11
    if ink.measure("".join(p for p, _ in tier), size12, "medium", track) > tw:
        line1, _ = caps_runs(x0, y, tier[:1], size12, track)
        line2, _ = caps_runs(x0, y + 18, [(tier[1][0].lstrip(" ·"), "mu"), tier[2]], size12, track)
        body += [line1, line2]
        y += 18
    else:
        body.append(caps_runs(x0, y, tier, size12, track)[0])

    name = drawable(get(ship, "name"), "display") or "unnamed"
    y += round(k["name"] * 0.72) + 14
    body.append(ink.text(x0, y, ink.fit(name, tw, k["name"], "display"), k["name"], "display", "tx"))
    liner = drawable(one_liner(ship))
    if liner:
        for i, line in enumerate(ink.balanced(liner, tw, k["line"], "body", 2)):
            y += (28 if phone else 34) if i == 0 else 22
            body.append(ink.text(x0, y, line, k["line"], "body", "tx", extra=' fill-opacity=".86"'))
    y += 16

    # the facts, between hairlines
    rows = [(drawable(str(a).upper(), "medium"), drawable(str(b))) for a, b in sp.get("rows", [])]
    for i, (label, value) in enumerate(rows):
        if i:
            body.append(ink.hline(x0, x1, y + .5, "ln", 1))
        body.append(caps(x0, y + 18.5, label, "mu", size12, 0.14))
        room = tw - ink.measure(label, size12, "medium", 0.14) - 16
        body.append(ink.text(x1, y + 19, ink.fit(value, room, 14), 14, "body", "tx", anchor="end"))
        y += k["row_h"]
    words = drawable(get(sp, "words"))
    if words:
        y += 6
        for line in ink.wrap(words, tw, k["words"], "body", 4):
            y += k["words_lh"]
            body.append(ink.text(x0, y, line, k["words"], "body", "tx", extra=' fill-opacity=".74"'))
    quote = ship.get("quote") or {}
    if get(quote, "text"):
        qtext = drawable(quote_text(get(quote, "text")), "display")
        y += 34
        qlines = ink.wrap(qtext, tw, k["quote"], "display", 2)
        whole_quote(ship, qlines)
        for i, line in enumerate(qlines):
            body.append(ink.text(x0, y, line, k["quote"], "display", "tx"))
            if i < len(qlines) - 1:
                y += k["quote"] + 4
        y += 20
        attr = attribution(quote, long=True)
        if ink.measure(attr, size12, "medium", 0.14) > tw and "  ·  " in attr:
            # too wide for the phone: the time on one line, the hash under it
            first, sha = attr.rsplit("  ·  ", 1)
            body.append(caps(x0, y, first, "mu", size12, 0.14))
            y += 18
            attr = sha
        body.append(caps(x0, y, attr, "mu", size12, 0.14))
    H = y + 24 if phone else max(y + 16, ph)
    H = int(-(-H // 2) * 2)      # even, so a 2x raster has whole pixels
    if phone:
        content = art_scene.ground(W, H) + scene_or_note(scene, 0, 0, pw, ph) + "".join(body)
    else:
        content = scene_or_note(scene, W - pw, (H - ph) / 2, pw, ph) + "".join(body)
    return ink.doc(W, H, content, "journal, " + spread_alt(ship), mode)


# --- a page ---------------------------------------------------------------------------------------

LEAF = dict(pic=160, gap=16, name=24, line=14, line_h=20, quote=16)


def leaf_width(phone: bool) -> tuple[float, float]:
    """(where a page's words start, how wide they run). On the desktop the first page's words
    start on the page's own left edge; a phone page has a ground, so its words step in."""
    return (SPREAD["phone"]["x0"], SPREAD["phone"]["tw"]) if phone else (0, LEAF_W - LEAF["gap"])


def leaf_layout(ships: list[dict]) -> int:
    """How many one-liner lines the shared height needs (pages sit side by side)."""
    tw = leaf_width(False)[1]
    return max((min(len(ink.wrap(drawable(one_liner(s)), tw, LEAF["line"])), 2) for s in ships if one_liner(s)),
               default=1)


def snug(s: str, width: float, size: float = 12, tracking: float = 0.12) -> float:
    """The caps tracking that fits s in width: 0.12, tightened to 0.06 at most
    ('GDSC SOLUTION CHALLENGE 2023' is a hair too wide for a page at 0.12)."""
    while tracking > 0.06 and ink.measure(s, size, "medium", tracking) > width:
        tracking = round(tracking - 0.01, 2)
    return tracking


def leaf_svg(ship: dict, mode: str, liner_lines: int = 2, phone: bool = False) -> str:
    x0, tw = leaf_width(phone)
    # a phone page is as wide as the spread above it; the desktop's three share a row
    W, scene = (ink.WP, f"{get(ship, 'slug')}-phone") if phone else (LEAF_W, get(ship, "slug"))
    pic = art_scene.size(scene)[1] if art_scene.has(scene) else LEAF["pic"]
    body = [scene_or_note(scene, 0, 0, W, pic)]

    y, small = (pic + 12, 11) if phone else (pic + 18, 12)
    prize = drawable(award(ship).upper(), "medium")
    body.append(caps(x0, y, prize, "au" if won(ship) else "tx", small, snug(prize, tw, small)))
    y += 18
    event = drawable(event_year(ship).upper(), "medium")
    body.append(caps(x0, y, event, "mu", small, snug(event, tw, small)))
    y += 28
    name = drawable(get(ship, "name"), "display") or "unnamed"
    body.append(ink.text(x0, y, ink.fit(name, tw, LEAF["name"], "display"), LEAF["name"], "display", "tx"))
    liner = drawable(one_liner(ship))
    lines = ink.balanced(liner, tw, LEAF["line"], "body", 2) if liner else []
    for i, line in enumerate(lines):
        body.append(ink.text(x0, y + 22 + i * LEAF["line_h"], line, LEAF["line"], "body", "tx",
                             extra=' fill-opacity=".86"'))
    y += 22 + ((len(lines) or 1) - 1 if phone else liner_lines - 1) * LEAF["line_h"]
    quote = ship.get("quote") or {}
    if get(quote, "text"):
        qtext = ink.fit(drawable(quote_text(get(quote, "text")), "display"), tw, LEAF["quote"], "display")
        whole_quote(ship, [qtext])
        body.append(ink.text(x0, y + 26, qtext, LEAF["quote"], "display", "tx"))
        body.append(caps(x0, y + 44, attribution(quote, long=False), "mu", small, 0.12))
    H = y + (68 if phone else 48)
    if phone:
        body.insert(0, art_scene.ground(W, H))
    return ink.doc(W, H, "".join(body), "journal, " + leaf_alt(ship), mode, grow=2 if phone else 1)
