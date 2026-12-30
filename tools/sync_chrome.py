#!/usr/bin/env python3
"""Write the same header, navigation drawer, footer and mobile dock into every page.

Usage:
    python3 tools/sync_chrome.py            # update the pages
    python3 tools/sync_chrome.py --check    # exit 1 if a page is out of date

The site has no build step, so each page holds its own copy. This file is the one place to
change them. A page takes part if it has a <header class="site-header"> and a <footer
class="site-footer">.

It also stamps the addresses of the stylesheet and the script with a hash of their content. Browsers
keep both for ten minutes, and without the stamp a returning visitor would see a new page with the
old styles. Run it after every change to assets/styles.css or assets/app.js. Standard library only.
"""
import hashlib
import pathlib
import re
import sys

SITE = pathlib.Path(__file__).resolve().parent.parent
REQUEST = "/engagements.html#request"
CTA = "Grade One Module"
NAV = (
    ("Product", "/index.html#product"),
    ("Methodology", "/methodology.html"),
    ("Results", "/evidence.html"),
    ("Compatibility", "/compatibility.html"),
    ("Pricing", "/engagements.html"),
    ("Trust", "/security.html"),
)
MORE = (("About", "/about.html"), ("For DV partners", "/partners.html"), ("Legal", "/legal.html"))
NO_DOCK = {"404.html", "order.html"}
GITHUB = "https://github.com/lemma-silicon"
FOOTER = (
    ("Product", (
        ("Lemma Gate", "/engagements.html#lemma-gate"),
        ("Lemma Audit", "/engagements.html#lemma-audit"),
        ("Lemma Assurance", "/engagements.html#lemma-assurance"),
        ("LVEF v2.0", "/methodology.html"),
        ("Sample report", "/demos/opentitan-rv-timer-executive.html"),
    )),
    ("Resources", (
        ("Results", "/evidence.html"),
        ("Compatibility", "/compatibility.html"),
        ("Eligibility worksheet", "/engagements.html#eligibility"),
        ("Lemma Gate on GitHub", f"{GITHUB}/lemma-gate"),
    )),
    ("Company", (
        ("About", "/about.html"),
        ("Trust center", "/security.html"),
        ("DV and formal partners", "/partners.html"),
        ("Additional services", "/engagements.html#additional"),
        ("Legal", "/legal.html"),
        ("LinkedIn", "https://www.linkedin.com/company/lemma-silicon"),
    )),
)
MAIL = (
    ("Assessments", "engagements@lemmasilicon.dev"),
    ("Founder", "founder@lemmasilicon.dev"),
    ("Security and disclosure", "security@lemmasilicon.dev"),
)


def mark(gradient):
    return f"""<svg class="mark" viewBox="5 5 54 54" aria-hidden="true" focusable="false">
  <defs><linearGradient id="{gradient}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7CF0DF"/><stop offset=".55" stop-color="#2EC4B6"/><stop offset="1" stop-color="#1C8FA8"/></linearGradient></defs>
  <path fill="url(#{gradient})" d="M8 11a3 3 0 0 1 3-3h7v38h22v10H11a3 3 0 0 1-3-3z"/>
  <path fill="currentColor" d="M56 53a3 3 0 0 1-3 3h-7V18H24V8h29a3 3 0 0 1 3 3z"/>
  <path fill="url(#{gradient})" d="M32 23.5l8.5 8.5-8.5 8.5-8.5-8.5z"/>
</svg>"""


def link(label, address, page):
    current = ' aria-current="page"' if address == f"/{page}" else ""
    outside = ' rel="noopener"' if address.startswith("https:") else ""
    return f'<a href="{address}"{current}{outside}>{label}</a>'


def header(page):
    items = "\n".join(f"          <li>{link(*entry, page)}</li>" for entry in NAV)
    return f"""<header class="site-header">
    <div class="container nav">
      <a class="brand" href="/">
{mark("lg-head")}
      <span class="wordmark"><b>Lemma</b> Silicon</span></a>
      <nav class="nav-primary" aria-label="Primary">
        <ul class="nav-links">
{items}
        </ul>
      </nav>
      <div class="nav-actions">
        <button class="icon-btn theme-toggle" type="button" data-theme-toggle aria-label="Switch to light theme">
          <svg class="icon-sun" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
          <svg class="icon-moon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>
        </button>
        <a class="btn btn--primary btn--sm nav-cta" href="{REQUEST}">{CTA}</a>
        <button class="icon-btn menu-btn" type="button" data-drawer-open aria-controls="nav-drawer" aria-expanded="false" aria-label="Open navigation menu">
          <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
        </button>
      </div>
    </div>
  </header>"""


def drawer(page):
    home = ' aria-current="page"' if page == "index.html" else ""
    items = "\n".join(f"      {link(*entry, page)}" for entry in (*NAV, *MORE))
    return f"""<div class="drawer" id="nav-drawer" role="dialog" aria-modal="true" aria-label="Site navigation">
    <div class="drawer-head">
      <a class="brand" href="/">
{mark("lg-drawer")}
      <span class="wordmark"><b>Lemma</b> Silicon</span></a>
      <button class="icon-btn" type="button" data-drawer-close aria-label="Close navigation menu">
        <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M6 6l12 12M18 6L6 18"/></svg>
      </button>
    </div>
    <nav aria-label="Mobile">
      <a href="/"{home}>Home</a>
{items}
    </nav>
    <a class="btn btn--primary" href="{REQUEST}">{CTA}</a>
  </div>"""


def footer(page):
    columns = ""
    for title, entries in FOOTER:
        items = "\n".join(f"            <li>{link(*entry, '')}</li>" for entry in entries)
        columns += f"""        <div>
          <h2>{title}</h2>
          <ul>
{items}
          </ul>
        </div>
"""
    mail = "\n".join(f'            <li><span class="email-role">{role}</span><a href="mailto:{box}">{box}</a></li>'
                     for role, box in MAIL)
    return f"""<footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <a class="brand" href="/">
{mark("lg-foot")}
          <span class="wordmark"><b>Lemma</b> Silicon</span></a>
          <p><strong>Independent Verification Assurance.</strong> Verification confidence. Independently measured.</p>
          <p>Dhaka &amp; Global Remote</p>
        </div>
{columns}        <div>
          <h2>Contact</h2>
          <ul>
{mail}
          </ul>
        </div>
      </div>
      <div class="footer-base">
        <span>© 2026 Lemma Silicon. Third-party names belong to their owners, and no endorsement is implied.</span>
        <span>No cookies, analytics or tracking scripts. Requests are built on your device and sent from your own email.</span>
      </div>
    </div>
  </footer>"""


def dock(page):
    return f"""<div class="dock">
    <a class="btn btn--primary" href="{REQUEST}">{CTA}</a>
    <span>No RTL needed to start</span>
  </div>"""


def replace(text, pattern, body, page):
    found = re.findall(pattern, text, re.S)
    if len(found) != 1:
        sys.exit(f"{page}: expected one match of {pattern}, found {len(found)}")
    return re.sub(pattern, lambda _: body, text, flags=re.S)


def stamp(text, page):
    for name in ("styles.css", "app.js"):
        version = hashlib.sha256((SITE / "assets" / name).read_bytes()).hexdigest()[:10]
        text = replace(text, rf'"/assets/{re.escape(name)}(?:\?v=[0-9a-f]+)?"', f'"/assets/{name}?v={version}"', page)
    return text


def synced(path):
    text, page = path.read_text(encoding="utf-8"), str(path.relative_to(SITE))
    text = replace(text, r'<header class="site-header">.*?</header>', header(page), page)
    text = replace(text, r'<div class="drawer" id="nav-drawer".*?</nav>.*?</a>\s*</div>', drawer(page), page)
    text = replace(text, r'<footer class="site-footer">.*?</footer>', footer(page), page)
    text = re.sub(r'\n\n  <div class="dock">.*?</div>', "", text, flags=re.S)
    if page not in NO_DOCK:
        text = text.replace("</footer>", "</footer>\n\n  " + dock(page), 1)
    return stamp(text, page)


def main():
    stale = []
    for path in (*sorted(SITE.glob("*.html")), SITE / "demos/index.html"):
        text = synced(path)
        if text != path.read_text(encoding="utf-8"):
            stale.append(str(path.relative_to(SITE)))
            if "--check" not in sys.argv[1:]:
                path.write_text(text, encoding="utf-8")
    print(("out of date: " if "--check" in sys.argv[1:] else "updated: ") + (", ".join(stale) or "none"))
    return 1 if stale and "--check" in sys.argv[1:] else 0


if __name__ == "__main__":
    sys.exit(main())
