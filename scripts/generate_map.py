"""The map screen at the top of the profile: cut the site's painting, draw the tiles.

Local only; CI never runs it. Run from the repo root.

  python scripts/generate_map.py cut --site ../PortfolioV5/client
      Needs Pillow. Reads the site's painted map (public/sect/map/map_full.webp),
      read-only, and writes into scripts/data/map/:
        desk-<stop>.jpg, phone-<stop>.jpg   one painting strip per map row
        strips.json                         where each strip sits
      Re-run it when the site's map changes, then draw. (The gate in the header
      is a scene picture: scripts/generate_scenes.py.)

  python scripts/generate_map.py
      Stdlib. Draws every tile through art_map.py into assets/map/ (dark,
      -light, -phone, and the gate row's -still twins) and rewrites the MAP
      block in README.md. Everything is drawn in memory first: a missing glyph
      or a bad strip writes nothing, and the old files stay.

The stop positions and the route (scripts/data/map/stops.json) were measured on
the live map at art3m1s.me on 2026-10-24.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import art_map
import ink
from readme_blocks import replace_block

README = "README.md"
START, END = "<!-- MAP:START -->", "<!-- MAP:END -->"
QUALITY = 84
MAX_FILE = 1_000_000     # bytes per tile; GitHub's image proxy drops files near 5 MB, and phones pay for every byte


def cut(site: Path) -> None:
    from PIL import Image

    painting = Image.open(site / "public/sect/map/map_full.webp").convert("RGB")
    if painting.size != (art_map.MAP_W, art_map.MAP_H):
        raise SystemExit(f"map_full.webp is {painting.size}, expected {art_map.MAP_W} x {art_map.MAP_H}")
    art_map.DATA.mkdir(parents=True, exist_ok=True)

    def save(im: Image.Image, name: str) -> None:
        im.save(art_map.DATA / f"{name}.jpg", quality=QUALITY, optimize=True, progressive=True)

    rows: dict[str, dict] = {}
    for kind in art_map.KINDS:
        geo = art_map.layout(kind)
        R = geo["R"]
        box = (round(geo["u0"] * art_map.MAP_W), round(art_map.V0 * art_map.MAP_H),
               round(geo["u1"] * art_map.MAP_W), round(art_map.V1 * art_map.MAP_H))
        full = painting.crop(box).resize((round(geo["pw"] * R), round(geo["ph"] * R)), Image.LANCZOS)
        rows[kind] = {}
        for name in art_map.ORDER:
            a, b = art_map.strip_band(geo, name)
            px0 = max(0, round((a - geo["py"]) * R))
            px1 = min(full.height, round((b - geo["py"]) * R))
            save(full.crop((0, px0, full.width, px1)), f"{kind}-{name}")
            rows[kind][name] = {"px0": px0, "px1": px1}

    meta = {"source": "PortfolioV5 client/public/sect/map/map_full.webp",
            "quality": QUALITY, "rows": rows}
    (art_map.DATA / "strips.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(f"map: cut {sum(len(r) for r in rows.values())} strips into {art_map.DATA}")


def draw() -> None:
    files = art_map.render_all()
    for path, svg in files.items():
        if len(svg.encode("utf-8")) > MAX_FILE:
            raise SystemExit(f"{path} is {len(svg.encode('utf-8'))} bytes, over {MAX_FILE}")
    changed = sum(ink.write_svg(Path(path), svg) for path, svg in files.items())
    print(f"map: {changed} of {len(files)} tile file(s) changed")
    try:
        if replace_block(README, START, END, art_map.readme_block()):
            print("map: README MAP block updated")
    except ValueError as error:
        print(f"map: {error}; README left alone", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description="Cut and draw the map screen.")
    sub = parser.add_subparsers(dest="cmd")
    c = sub.add_parser("cut", help="cut the site's painted map into strips (Pillow)")
    c.add_argument("--site", type=Path, default=Path("../PortfolioV5/client"))
    args = parser.parse_args()
    if args.cmd == "cut":
        cut(args.site)
    draw()


if __name__ == "__main__":
    main()
