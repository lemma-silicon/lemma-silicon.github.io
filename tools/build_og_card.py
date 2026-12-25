#!/usr/bin/env python3
"""Render assets/og-card.png (1200x630), the social preview card.

Usage:
    python3 tools/build_og_card.py FONT_DIR

FONT_DIR holds these variable fonts from github.com/google/fonts (OFL):
    PlusJakartaSans.ttf  Inter.ttf  JetBrainsMono.ttf
Requires Pillow. The card is drawn at 2x and downsampled for clean edges.
"""
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

WIDTH, HEIGHT, SCALE = 1200, 630, 2
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "og-card.png"

CANVAS = (12, 16, 23)
SURFACE = (19, 25, 36)
SURFACE_2 = (24, 32, 48)
TEXT = (226, 232, 240)
TEXT_2 = (148, 163, 184)
LABEL = (130, 145, 168)
MUTED = (100, 116, 139)
TEAL = (46, 196, 182)
LINE = (148, 163, 184)


def s(value):
    return int(round(value * SCALE))


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


class Fonts:
    def __init__(self, folder):
        self.folder = pathlib.Path(folder)

    def get(self, filename, size, weight):
        font = ImageFont.truetype(str(self.folder / filename), s(size))
        # Set the weight axis and leave any other axis (optical size) at default.
        axes = font.get_variation_axes()
        values = []
        for axis in axes:
            name = axis.get("name", b"")
            name = name.decode() if isinstance(name, bytes) else name
            values.append(weight if name.lower() in ("weight", "wght") else axis["default"])
        font.set_variation_by_axes(values)
        return font

    def head(self, size, weight=800):
        return self.get("PlusJakartaSans.ttf", size, weight)

    def body(self, size, weight=400):
        return self.get("Inter.ttf", size, weight)

    def mono(self, size, weight=500):
        return self.get("JetBrainsMono.ttf", size, weight)


def layer():
    return Image.new("RGBA", (s(WIDTH), s(HEIGHT)), (0, 0, 0, 0))


def background():
    image = Image.new("RGBA", (s(WIDTH), s(HEIGHT)), CANVAS + (255,))

    glow = layer()
    ImageDraw.Draw(glow).ellipse(box(180, -340, 1020, 250), fill=TEAL + (46,))
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(s(110))))

    grid = layer()
    draw = ImageDraw.Draw(grid)
    for x in range(0, WIDTH + 1, 40):
        draw.line([(s(x), 0), (s(x), s(HEIGHT))], fill=LINE + (16,), width=s(1))
    for y in range(0, HEIGHT + 1, 40):
        draw.line([(0, s(y)), (s(WIDTH), s(y))], fill=LINE + (16,), width=s(1))
    image.alpha_composite(grid)
    return image


def monogram(image, x, y, size):
    """The two interlocking L shapes and proven core, as in assets/favicon.svg."""
    u = size / 48.0

    def pts(*points):
        return [(s(x + (px - 8) * u), s(y + (py - 8) * u)) for px, py in points]

    grad = Image.new("RGB", (2, 2))
    grad.putdata([(124, 240, 223), (46, 196, 182), (46, 196, 182), (28, 143, 168)])
    fill = grad.resize(image.size, Image.BILINEAR)
    mask = Image.new("L", image.size, 0)
    teal = ImageDraw.Draw(mask)
    teal.polygon(pts((8, 8), (18, 8), (18, 46), (40, 46), (40, 56), (8, 56)), fill=255)
    teal.polygon(pts((32, 23.5), (40.5, 32), (32, 40.5), (23.5, 32)), fill=255)
    # Grade across the mark itself, not across the whole card.
    box_px = (s(x), s(y), s(x + size), s(y + size))
    local = grad.resize((box_px[2] - box_px[0], box_px[3] - box_px[1]), Image.BILINEAR)
    fill.paste(local, box_px[:2])
    image.paste(fill, (0, 0), mask)
    ImageDraw.Draw(image).polygon(pts((56, 56), (46, 56), (46, 18), (24, 18), (24, 8), (56, 8)), fill=(244, 248, 252))


def die_panel(image):
    """The layout render on the right, framed."""
    die = Image.open(OUT.parent / "img" / "neorv32-layout.webp").convert("RGB")
    size = s(392)
    die = die.resize((size, size), Image.LANCZOS)
    x, y = s(752), s(64)
    frame = ImageDraw.Draw(image)
    frame.rounded_rectangle(box(744, 56, 1152, 464), radius=s(22), fill=(24, 46, 62), outline=(78, 150, 160), width=s(1.5))
    mask = Image.new("L", die.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=s(15), fill=255)
    image.paste(die, (x, y), mask)


def tracked(draw, xy, text, font, fill, tracking):
    x, y = s(xy[0]), s(xy[1])
    for char in text:
        draw.text((x, y), char, font=font, fill=fill, anchor="ls")
        x += draw.textlength(char, font=font) + s(tracking)


def render(font_dir):
    fonts = Fonts(font_dir)
    image = background()
    draw = ImageDraw.Draw(image)

    die_panel(image)
    monogram(image, 72, 62, 56)
    tracked(draw, (148, 102), "LEMMA", fonts.head(27, 800), TEXT, 4.6)
    tracked(draw, (282, 102), "SILICON", fonts.head(27, 400), TEXT, 4.6)
    tracked(draw, (72, 186), "PRE-SILICON VERIFICATION & GATING", fonts.mono(16, 500), TEAL, 2.0)

    title = fonts.head(50, 800)
    for line, top in (("Deterministic", 260), ("Verification &", 320), ("Physical Gating", 380)):
        draw.text((s(70), s(top)), line, font=title, fill=TEXT, anchor="ls")
    draw.text((s(72), s(440)), "Find what a passing testbench misses.", font=fonts.body(24, 400), fill=TEXT_2, anchor="ls")

    draw.rounded_rectangle(box(72, 476, 322, 532), radius=s(11), fill=TEAL)
    draw.text((s(197), s(504)), "Start your order  →", font=fonts.body(21, 600), fill=(5, 24, 26), anchor="mm")

    draw.text((s(1148), s(494)), "NEORV32 layout from our flow · a design file", font=fonts.mono(12, 400), fill=LABEL, anchor="rm")
    draw.line([(s(72), s(566)), (s(1128), s(566))], fill=(44, 54, 72), width=s(1))
    draw.text((s(72), s(596)), "RTL to open-PDK physical gating", font=fonts.mono(16, 400), fill=LABEL, anchor="lm")
    draw.text((s(1128), s(596)), "lemmasilicon.dev", font=fonts.mono(18, 600), fill=TEAL, anchor="rm")

    final = image.convert("RGB").resize((WIDTH, HEIGHT), Image.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    final.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} ({final.width}x{final.height}, {OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    render(sys.argv[1])
