#!/usr/bin/env python3
"""Draw a SKY130 layout (GDSII) in the Lemma Silicon palette.

The picture is drawn from the layout file itself. Nothing is invented or added.

usage: python3 tools/render_layout.py LAYOUT.gds OUT_PREFIX
writes OUT_PREFIX.webp (1600 px) and OUT_PREFIX-800.webp
"""
import math
import struct
import sys

from PIL import Image, ImageChops, ImageDraw

# (GDS layer, datatype) -> (colour, strength), drawn bottom to top.
LAYERS = [
    ((64, 20), (18, 30, 56), 0.80),     # n-well
    ((65, 20), (24, 52, 92), 0.55),     # diffusion
    ((66, 20), (70, 58, 132), 0.50),    # poly
    ((67, 20), (20, 70, 100), 0.55),    # local interconnect
    ((68, 20), (10, 104, 118), 0.58),   # metal 1
    ((69, 20), (46, 214, 196), 0.44),   # metal 2
    ((70, 20), (74, 126, 255), 0.46),   # metal 3
    ((71, 20), (240, 176, 76), 0.24),   # metal 4
    ((72, 20), (255, 226, 180), 0.30),  # metal 5
]
BACKGROUND = (5, 9, 17)
SUPERSAMPLE = 3200


def gds_real(data):
    """Decode the excess-64, base-16 floating point format of GDSII."""
    value = int.from_bytes(data[1:8], "big") / float(1 << 56)
    value *= 16.0 ** ((data[0] & 0x7F) - 64)
    return -value if data[0] & 0x80 else value


def read_gds(path):
    cells, cell, element = {}, None, None
    with open(path, "rb") as handle:
        buf = handle.read()
    pos = 0
    while pos + 4 <= len(buf):
        size, kind = struct.unpack_from(">HB", buf, pos)
        if size < 4:
            break
        data = buf[pos + 4:pos + size]
        pos += size
        if kind == 0x06:                                    # STRNAME
            cell = cells[data.rstrip(b"\0").decode()] = {"shapes": [], "refs": []}
        elif kind in (0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x2D):  # element start
            element = {"kind": kind, "width": 0, "angle": 0.0, "mirror": False}
        elif element is None:
            continue
        elif kind == 0x0D:
            element["layer"] = struct.unpack(">h", data)[0]
        elif kind == 0x0E:
            element["datatype"] = struct.unpack(">h", data)[0]
        elif kind == 0x0F:
            element["width"] = abs(struct.unpack(">i", data)[0])
        elif kind == 0x10:
            values = struct.unpack(">%di" % (len(data) // 4), data)
            element["xy"] = list(zip(values[::2], values[1::2]))
        elif kind == 0x12:
            element["name"] = data.rstrip(b"\0").decode()
        elif kind == 0x13:
            element["colrow"] = struct.unpack(">hh", data)
        elif kind == 0x1A:
            element["mirror"] = bool(data[0] & 0x80)
        elif kind == 0x1C:
            element["angle"] = gds_real(data)
        elif kind == 0x11:                                  # ENDEL
            if element["kind"] in (0x08, 0x09):
                cell["shapes"].append(element)
            elif element["kind"] in (0x0A, 0x0B):
                cell["refs"].append(element)
            element = None
    return cells


def placements(ref):
    if ref["kind"] == 0x0A:
        yield ref["xy"][0]
        return
    columns, rows = ref["colrow"]
    (x0, y0), (xc, yc), (xr, yr) = ref["xy"]
    for i in range(columns):
        for j in range(rows):
            yield (x0 + (xc - x0) * i / columns + (xr - x0) * j / rows,
                   y0 + (yc - y0) * i / columns + (yr - y0) * j / rows)


def flatten(cells, name, matrix, wanted, out):
    a, b, c, d, tx, ty = matrix
    cell = cells[name]
    for shape in cell["shapes"]:
        key = (shape.get("layer"), shape.get("datatype"))
        if key in wanted:
            points = [(a * x + b * y + tx, c * x + d * y + ty) for x, y in shape["xy"]]
            out[key].append((shape["kind"], shape["width"], points))
    for ref in cell["refs"]:
        angle = math.radians(ref["angle"])
        cos, sin = round(math.cos(angle), 9), round(math.sin(angle), 9)
        flip = -1.0 if ref["mirror"] else 1.0
        ra, rb, rc, rd = cos, -sin * flip, sin, cos * flip
        for ox, oy in placements(ref):
            child = (a * ra + b * rc, a * rb + b * rd, c * ra + d * rc, c * rb + d * rd,
                     a * ox + b * oy + tx, c * ox + d * oy + ty)
            flatten(cells, ref["name"], child, wanted, out)


def main(source, prefix):
    cells = read_gds(source)
    referenced = {ref["name"] for cell in cells.values() for ref in cell["refs"]}
    top = max((n for n in cells if n not in referenced), key=lambda n: len(cells[n]["refs"]))
    wanted = {key for key, _, _ in LAYERS}
    shapes = {key: [] for key in wanted}
    flatten(cells, top, (1, 0, 0, 1, 0, 0), wanted, shapes)

    points = [p for group in shapes.values() for _, _, pts in group for p in pts]
    x0, y0 = min(p[0] for p in points), min(p[1] for p in points)
    span = max(max(p[0] for p in points) - x0, max(p[1] for p in points) - y0)
    scale = (SUPERSAMPLE - 1) / span

    canvas = Image.new("RGB", (SUPERSAMPLE, SUPERSAMPLE), BACKGROUND)
    black = Image.new("RGB", canvas.size, (0, 0, 0))
    for key, colour, strength in LAYERS:
        mask = Image.new("L", canvas.size, 0)
        draw = ImageDraw.Draw(mask)
        fill = int(255 * strength)
        for kind, width, pts in shapes[key]:
            xy = [((x - x0) * scale, SUPERSAMPLE - 1 - (y - y0) * scale) for x, y in pts]
            if kind == 0x08:
                draw.polygon(xy, fill=fill)
            else:
                draw.line(xy, fill=fill, width=max(1, round(width * scale)))
        layer = Image.composite(Image.new("RGB", canvas.size, colour), black, mask)
        canvas = ImageChops.screen(canvas, layer)
        print("layer %s: %d shapes" % (key, len(shapes[key])))

    # Colour grade only: a corner-to-corner sheen. No geometry is changed.
    corners = Image.new("RGB", (2, 2))
    corners.putdata([(120, 255, 236), (150, 186, 255), (150, 255, 210), (255, 190, 140)])
    canvas = ImageChops.multiply(canvas, corners.resize(canvas.size, Image.BILINEAR))
    canvas = canvas.point([min(255, round(v * 1.55)) for v in range(256)] * 3)

    # Tone: deepen the shadows and let the edges fall away.
    canvas = canvas.point([round(255 * (v / 255.0) ** 1.08) for v in range(256)] * 3)
    glow = Image.radial_gradient("L").resize(canvas.size)
    glow = glow.point([round(255 - 110 * min(1.0, v / 255.0) ** 2) for v in range(256)])
    canvas = ImageChops.multiply(canvas, Image.merge("RGB", (glow, glow, glow)))

    for size, suffix in ((1600, ""), (800, "-800")):
        canvas.resize((size, size), Image.LANCZOS).save(
            "%s%s.webp" % (prefix, suffix), "WEBP", quality=82, method=6)
    print("top cell %s, %.1f um square" % (top, span / 1000.0))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
