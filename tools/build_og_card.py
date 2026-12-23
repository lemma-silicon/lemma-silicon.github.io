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


def monogram(draw, x, y, size):
    """The die-and-turnstile mark, on the same 32-unit grid as the SVG."""
    u = size / 32.0

    def pt(px, py):
        return (s(x + px * u), s(y + py * u))

    def stroke(a, b, colour, width):
        draw.line([pt(*a), pt(*b)], fill=colour, width=s(width * u))
        radius = width * u / 2
        for px, py in (a, b):
            cx, cy = x + px * u, y + py * u
            draw.ellipse(box(cx - radius, cy - radius, cx + radius, cy + radius), fill=colour)

    for a, b in (((12, 2.5), (12, 5)), ((20, 2.5), (20, 5)), ((12, 27), (12, 29.5)), ((20, 27), (20, 29.5)),
                 ((2.5, 12), (5, 12)), ((2.5, 20), (5, 20)), ((27, 12), (29.5, 12)), ((27, 20), (29.5, 20))):
        stroke(a, b, MUTED, 1.6)
    draw.rounded_rectangle([pt(5, 5), pt(27, 27)], radius=s(5.5 * u), outline=TEXT, width=s(2 * u))
    stroke((12.25, 11), (12.25, 21), TEAL, 2.4)
    stroke((12.25, 16), (20, 16), TEAL, 2.4)
    draw.rounded_rectangle([pt(18.5, 13.75), pt(23, 18.25)], radius=s(1.2 * u), fill=TEAL)


def tracked(draw, xy, text, font, fill, tracking):
    x, y = s(xy[0]), s(xy[1])
    for char in text:
        draw.text((x, y), char, font=font, fill=fill, anchor="ls")
        x += draw.textlength(char, font=font) + s(tracking)


def schematic(draw, fonts):
    nodes = ["RTL + SPEC", "PROOF", "CLOUD P&R", "GATE L1–L5", "SHA-256"]
    left, top, width, height, gap = 72, 470, 176, 62, 44
    label = fonts.mono(15, 600)
    for index, name in enumerate(nodes):
        x = left + index * (width + gap)
        last = index == len(nodes) - 1
        fill = (17, 45, 51) if last else SURFACE_2
        outline = TEAL if last else (58, 70, 92)
        draw.rounded_rectangle(box(x, top, x + width, top + height), radius=s(11),
                               fill=fill, outline=outline, width=s(1.5))
        draw.text((s(x + width / 2), s(top + height / 2)), name, font=label,
                  fill=TEAL if last else TEXT, anchor="mm")
        if not last:
            y = top + height / 2
            draw.line([(s(x + width + 4), s(y)), (s(x + width + gap - 10), s(y))], fill=TEAL, width=s(2))
            tip = x + width + gap - 3
            draw.polygon([(s(tip), s(y)), (s(tip - 10), s(y - 6)), (s(tip - 10), s(y + 6))], fill=TEAL)


def render(font_dir):
    fonts = Fonts(font_dir)
    image = background()
    draw = ImageDraw.Draw(image)

    monogram(draw, 66, 52, 76)
    draw.text((s(158), s(90)), "Lemma Silicon", font=fonts.head(34, 700), fill=TEXT, anchor="lm")
    tracked(draw, (72, 186), "AUDITABLE PRE-SILICON INFRASTRUCTURE", fonts.mono(17, 500), TEAL, 2.4)

    title = fonts.head(62, 800)
    draw.text((s(70), s(264)), "Deterministic Verification", font=title, fill=TEXT, anchor="ls")
    draw.text((s(70), s(338)), "& Physical Sign-Off", font=title, fill=TEXT, anchor="ls")
    draw.text((s(72), s(398)), "Formal proof  ·  Mutation analysis  ·  Pinned OpenROAD  ·  BYOC",
              font=fonts.body(24, 400), fill=TEXT_2, anchor="ls")

    schematic(draw, fonts)

    draw.line([(s(72), s(566)), (s(1128), s(566))], fill=(44, 54, 72), width=s(1))
    draw.text((s(72), s(596)), "RTL to physical sign-off", font=fonts.mono(16, 400), fill=LABEL, anchor="lm")
    draw.text((s(1128), s(596)), "lemmasilicon.dev", font=fonts.mono(18, 600), fill=TEAL, anchor="rm")

    final = image.convert("RGB").resize((WIDTH, HEIGHT), Image.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    final.save(OUT, "PNG", optimize=True)
    print(f"wrote {OUT} ({final.width}x{final.height}, {OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    render(sys.argv[1])
