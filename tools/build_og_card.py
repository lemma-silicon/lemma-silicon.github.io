#!/usr/bin/env python3
"""Render assets/og-card.png (1200x630), the social preview card, from tools/og_card.html.

Usage:
    python3 tools/build_og_card.py [CHROME]

Needs Chrome or Chromium, and a network for the fonts. Standard library only.
"""
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "assets" / "og-card.png"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def render(chrome):
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
             f"--user-data-dir={profile}", "--window-size=1200,630", "--virtual-time-budget=8000",
             f"--screenshot={OUT}", (HERE / "og_card.html").as_uri()],
            check=True, capture_output=True, timeout=60)
    width, height = (int.from_bytes(OUT.read_bytes()[at:at + 4], "big") for at in (16, 20))
    if (width, height) != (1200, 630):
        sys.exit(f"the card is {width}x{height}")
    print(f"wrote {OUT} ({OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    render(sys.argv[1] if len(sys.argv) > 1 else CHROME)
