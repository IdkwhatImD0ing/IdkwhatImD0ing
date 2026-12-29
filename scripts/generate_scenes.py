"""Cut the profile's scene pictures out of captures of my site's 3D scene.

On art3m1s.me the words stand on ink that soaks into the picture, with no box
round anything. The profile does the same with its pictures: each one is a cut
of the real scene whose edges are soaked away with an uneven, feathered wash
(the recipe of the site's scripts/sect/ink_wash.py), so the words stand on the
page itself and the same file works on GitHub's dark and light pages.

Local only: needs Pillow and numpy. CI never runs this; scripts/art_scene.py
embeds the files it writes. Run from the repo root:

  python scripts/generate_scenes.py

Reads scripts/data/scene/scenes.json and the captures it names (same folder),
writes scripts/data/scene/cut/<name>.webp (with alpha, at 2x). Then redraw what
uses them: generate_map.py (gate), render_hacklog.py (forge), generate_arena.py
(arena), generate_chrome.py (summit).

New captures (after the site's scene changes): the notes in scenes.json say
which view each one is. Never open the site on Bill's laptop for this; it is a
heavy 3D page. Take them on a rented machine.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

DATA = Path("scripts/data/scene")
SCALE = 2
QUALITY = 84


def noise(w: int, h: int, nx: int, ny: int, rng: np.random.Generator) -> np.ndarray:
    small = Image.fromarray((rng.random((ny, nx)) * 255).astype(np.uint8))
    return np.asarray(small.resize((w, h), Image.BICUBIC), np.float32) / 255 - 0.5


def fbm(w: int, h: int, n: int, rng: np.random.Generator, octaves: int = 5) -> np.ndarray:
    out = np.zeros((h, w), np.float32)
    for o in range(octaves):
        k = n * 2 ** o
        out += noise(w, h, max(2, round(k * w / h)), max(2, k), rng) * 0.55 ** o
    return out


def step(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def wash(w: int, h: int, scene: dict) -> np.ndarray:
    """How much of the picture shows (0..1): none at a soaked side, whole past it."""
    rng = np.random.default_rng(scene["seed"])
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (x + 0.5) / w, (y + 0.5) / h
    big, fine = fbm(w, h, 2, rng), fbm(w, h, 9, rng)
    show = np.ones((h, w), np.float32)
    for side, way in (("left", x), ("right", 1 - x), ("top", y), ("bottom", 1 - y)):
        if not scene.get(side):
            continue
        gone, whole = scene[side]
        reach = whole - gone
        # the edge wanders by its own feather's width: far in, but never so far out that the cut's straight edge shows
        wander = np.minimum(big * 0.75 + fine * 0.16, 0.12) * reach * step(0, reach * 0.35, way - gone)
        show *= step(gone, whole, way + wander) * step(0, 0.02, way)
    return show


def main() -> None:
    spec = json.loads((DATA / "scenes.json").read_text(encoding="utf-8"))
    out = DATA / "cut"
    out.mkdir(parents=True, exist_ok=True)
    for name, scene in spec["scenes"].items():
        w, h = (round(v * SCALE) for v in scene["size"])
        x0, y0, x1, y1 = scene["box"]
        if abs((x1 - x0) / (y1 - y0) - w / h) > 0.02 * w / h:
            raise SystemExit(f"{name}: the box is {(x1 - x0) / (y1 - y0):.3f} wide to tall, the size {w / h:.3f}")
        im = Image.open(DATA / scene["from"]).convert("RGB").crop((x0, y0, x1, y1)).resize((w, h), Image.LANCZOS)
        im.putalpha(Image.fromarray((wash(w, h, scene) * 255).round().astype(np.uint8)))
        file = out / f"{name}.webp"
        im.save(file, quality=QUALITY, alpha_quality=90, method=6)
        print(f"{file.as_posix()} {w} x {h}, {file.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
