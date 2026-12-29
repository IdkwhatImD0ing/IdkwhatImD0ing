"""The profile's scene pictures: cuts of my site's 3D scene, soaked into the page.

Stdlib only (CI draws the journal with it). scripts/generate_scenes.py cuts the
pictures (scripts/data/scene/cut/<name>.webp, with alpha, at 2x) from the
captures and boxes in scripts/data/scene/scenes.json; this module places them.

The rule comes from art3m1s.me's readers: no frames and no cards. The words
stand on the page, the picture stands beside them, and its edges soak away. A
desktop drawing has no ground of its own. A phone gets the dark drawing on both
themes, so a phone drawing starts with ground().
"""

from __future__ import annotations

import base64
import json
from functools import lru_cache
from pathlib import Path

import ink

DATA = Path("scripts/data/scene")


@lru_cache(maxsize=1)
def spec() -> dict:
    return json.loads((DATA / "scenes.json").read_text(encoding="utf-8"))


def artifact(slug: str) -> tuple[str, str] | None:
    """(Chinese, English) name of a build's object in the site's forge, or None."""
    names = spec()["artifacts"].get(slug)
    return (names[0], names[1]) if names else None


def size(name: str) -> tuple[int, int]:
    w, h = spec()["scenes"][name]["size"]
    return w, h


def has(name: str) -> bool:
    """Only scenes.json says which builds have a picture. One it lists whose file
    is missing is an error (picture() raises), so CI keeps the old drawings."""
    return name in spec()["scenes"]


def picture(name: str, x: float, y: float) -> str:
    w, h = size(name)
    data = base64.b64encode((DATA / "cut" / f"{name}.webp").read_bytes()).decode("ascii")
    return (f'<image href="data:image/webp;base64,{data}" x="{ink.fmt(x)}" y="{ink.fmt(y)}" '
            f'width="{w}" height="{h}"/>')


def ground(w: float, h: float, y: float = 0) -> str:
    """What a phone drawing stands on: the colour of GitHub's dark page."""
    return f'<rect x="0" y="{ink.fmt(y)}" width="{ink.fmt(w)}" height="{ink.fmt(h)}" fill="{ink.PAGE_DARK}"/>'
