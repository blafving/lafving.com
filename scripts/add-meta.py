#!/usr/bin/env python3
"""Add link-preview tags (description, Open Graph, Twitter) to every page under pages/.

Run after adding, editing or regenerating a page:  python3 scripts/add-meta.py
Safe to repeat: it replaces its own block. The title comes from <title>, the description from
the page's own subtitle or first paragraph. index.html keeps its own hand-written tags.
Standard library only.
"""
import html, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://lafving.com"
IMAGE = f"{SITE}/og-image.png"
ALT = "Brandon Lafving, AI product and project manager"
START, END = "  <!-- link preview: scripts/add-meta.py -->\n", "  <!-- /link preview -->\n"
OVERRIDES = {
    "pages/work.html": "Products, projects and prototypes by Brandon Lafving.",
    "pages/writing.html": "Stories and ideas by Brandon Lafving.",
    "pages/about.html": "About Brandon Lafving — AI product and project manager at Wharton.",
}


def text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()


def shorten(s, limit=200):
    if len(s) <= limit:
        return s
    cut = s[:limit]
    end = max(cut.rfind(". "), cut.rfind("? "))
    return cut[: end + 1] if end > 60 else cut.rsplit(" ", 1)[0].rstrip(",;:—– ") + "…"


def describe(rel, page):
    if rel in OVERRIDES:
        return OVERRIDES[rel]
    for pattern in (
        r'<p class="page-subtitle">(.*?)</p>',
        r'<h1 class="page-heading">.*?</h1>\s*<(?:p|div)[^>]*>(.*?)</(?:p|div)>',
        r'<h1 class="child-heading">.*?</h1>\s*<div style="font-size:14px[^>]*>(.*?)</div>',
        r'<div class="child-body">.*?<p[^>]*>(.*?)</p>',
    ):
        m = re.search(pattern, page, re.S)
        if m and text(m[1]):
            return shorten(text(m[1]))
    raise SystemExit(f"{rel}: no description found; add one to OVERRIDES")


def apply(rel, page):
    """Return the page with its link-preview block added or refreshed."""
    page = re.sub(re.escape(START) + ".*?" + re.escape(END), "", page, flags=re.S)
    title = text(re.search(r"<title>(.*?)</title>", page, re.S)[1])
    title = re.sub(r" — \w+ \| Brandon Lafving$", "", title)
    e = lambda s: html.escape(s, quote=True)
    t, d, url = e(title), e(describe(rel, page)), f"{SITE}/{rel}"
    if re.search(r'<meta (name="description"|property="og:)', page):
        page = re.sub(r'[ \t]*<meta (?:name="(?:description|twitter:[^"]+)"|property="og:[^"]+")[^>]*>\n', "", page)
    kind = "article" if rel.count("/") > 1 else "website"
    block = START + "".join(f"  {tag}\n" for tag in (
        f'<meta name="description" content="{d}" />',
        f'<meta property="og:type" content="{kind}" />',
        '<meta property="og:site_name" content="Brandon Lafving" />',
        f'<meta property="og:url" content="{url}" />',
        f'<meta property="og:title" content="{t}" />',
        f'<meta property="og:description" content="{d}" />',
        f'<meta property="og:image" content="{IMAGE}" />',
        '<meta property="og:image:width" content="1200" />',
        '<meta property="og:image:height" content="630" />',
        f'<meta property="og:image:alt" content="{ALT}" />',
        '<meta name="twitter:card" content="summary_large_image" />',
    )) + END
    page, n = re.subn(r"(</title>\n)", lambda m: m[1] + block, page, count=1)
    assert n == 1, rel
    return page


if __name__ == "__main__":
    for path in sorted((ROOT / "pages").rglob("*.html")):
        old = path.read_text(encoding="utf-8")
        new = apply(path.relative_to(ROOT).as_posix(), old)
        if new != old:
            path.write_text(new, encoding="utf-8")
            print("updated", path.relative_to(ROOT))
