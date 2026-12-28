#!/usr/bin/env python3
"""Print the PDFs of the site from their HTML: the two-page reports and the worksheet.

Usage:
    python3 tools/build_pdfs.py [CHROME]

Run it after scripts/update_opentitan_evidence.py has changed a report in demos/, or after a
change to tools/worksheet.html. It stops if a PDF does not have the expected number of pages.
Needs Chrome or Chromium, and a network for the fonts. Standard library only.
"""
import pathlib
import re
import subprocess
import sys
import tempfile

SITE = pathlib.Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PAGES = {
    "demos/opentitan-xbar-main-lvef2-executive.html": ("demos/opentitan-xbar-main-lvef2-executive.pdf", 2),
    "demos/opentitan-esc-timer-lvef2-executive.html": ("demos/opentitan-esc-timer-lvef2-executive.pdf", 2),
    "demos/opentitan-rv-timer-executive.html": ("demos/opentitan-rv-timer-executive.pdf", 2),
    "demos/opentitan-xbar-main-executive.html": ("demos/opentitan-xbar-main-executive.pdf", 2),
    "tools/worksheet.html": ("assets/docs/lemma-audit-eligibility-worksheet.pdf", 1),
}


def main(chrome):
    for source, (target, expected) in PAGES.items():
        out = SITE / target
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as profile:
            subprocess.run([chrome, "--headless=new", "--disable-gpu", f"--user-data-dir={profile}", "--no-pdf-header-footer",
                            "--virtual-time-budget=8000", f"--print-to-pdf={out}", (SITE / source).as_uri()],
                           check=True, capture_output=True, timeout=90)
        found = len(re.findall(rb"/Type\s*/Page\b", out.read_bytes()))
        if found != expected:
            sys.exit(f"{target} has {found} pages, not {expected}")
        print(f"{target}: {found} page(s), {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else CHROME)
