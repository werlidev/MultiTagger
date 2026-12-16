from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

SIZES = (16, 24, 32, 48, 64, 128, 256)
SUPERSAMPLE = 8
TOP = (188, 70, 150)
BOTTOM = (88, 32, 108)
INK = (255, 232, 245)
GLYPH_SCALE = 9.0
STROKE = 2.0


def _arc(cx: float, cy: float, radius: float, start: float, end: float, steps: int = 24) -> list[tuple[float, float]]:
    return [
        (
            cx + radius * math.cos(math.radians(start + (end - start) * index / steps)),
            cy + radius * math.sin(math.radians(start + (end - start) * index / steps)),
        )
        for index in range(steps + 1)
    ]


def draw(size: int) -> Image.Image:
    edge = size * SUPERSAMPLE
    unit = edge / 256
    center = edge / 2

    def place(x: float, y: float) -> tuple[float, float]:
        return center + (x - 11.75) * GLYPH_SCALE * unit, center + (y - 12.0) * GLYPH_SCALE * unit

    canvas = Image.new("RGBA", (edge, edge), (0, 0, 0, 0))
    paint = ImageDraw.Draw(canvas)
    for row in range(edge):
        mix = row / max(1, edge - 1)
        colour = tuple(round(TOP[i] + (BOTTOM[i] - TOP[i]) * mix) for i in range(3)) + (255,)
        paint.rectangle((0, row, edge, row + 1), fill=colour)
    tile = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, edge - 1, edge - 1), radius=round(edge * 0.23), fill=255)
    canvas.putalpha(tile)

    width = max(1, round(STROKE * GLYPH_SCALE * unit))
    radius = width / 2
    glyph = Image.new("L", canvas.size, 0)
    pen = ImageDraw.Draw(glyph)

    def stroke(points: list[tuple[float, float]], closed: bool = False) -> None:
        mapped = [place(x, y) for x, y in points]
        if closed:
            mapped.append(mapped[0])
        pen.line(mapped, fill=255, width=width, joint="curve")
        for x, y in (mapped if closed else (mapped[0], mapped[-1])):
            pen.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)

    outline = _arc(6.5, 6.5, 2.5, 180, 270)
    outline += [(12.0, 4.0), (19.5, 11.5), (19.5, 17.5)]
    outline += _arc(17.0, 17.5, 2.5, 0, 90)
    outline += [(6.5, 20.0)]
    outline += _arc(6.5, 17.5, 2.5, 90, 180)
    outline += [(4.0, 6.5)]
    stroke(outline, closed=True)
    stroke([(8.0, 4.0), (8.0, 10.5), (11.0, 13.0), (14.0, 10.5), (14.0, 4.0)])

    dot_x, dot_y = place(8.2, 15.6)
    dot = (1.1 + STROKE / 2) * GLYPH_SCALE * unit
    pen.ellipse((dot_x - dot, dot_y - dot, dot_x + dot, dot_y + dot), fill=255)

    ink = Image.new("RGBA", canvas.size, INK + (255,))
    ink.putalpha(glyph)
    canvas.alpha_composite(ink)
    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def main() -> None:
    target = Path(__file__).resolve().parent / "MultiTagger.ico"
    frames = [draw(size) for size in SIZES]
    frames[-1].save(
        target,
        format="ICO",
        sizes=[(size, size) for size in SIZES],
        append_images=frames[:-1],
    )
    print(f"{target} ({target.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
