#!/usr/bin/env python3
# /// script
# dependencies = ["pyyaml", "markdown"]
# ///
"""Build the child pages in pages/<type>/ from the Markdown in sitemap/.

  uv run scripts/generate-pages.py                    list pages that differ from their Markdown
  uv run scripts/generate-pages.py story/at-wharton   write that page (several can be named)
  uv run scripts/generate-pages.py --all              write every existing page that differs

Link previews are added too. index.html and the parent pages (stories.html, ideas.html, ...)
are edited by hand.
"""

import argparse
import importlib.util
import pathlib
import re
import sys
import yaml
import markdown

BASE = pathlib.Path(__file__).resolve().parent.parent
PAGES = f"{BASE}/pages"
SITEMAP = f"{BASE}/sitemap"

# Common CSS for all child pages
CSS = """
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    :root {
      --bg: #0b0f15; --bg-2: #111620; --bg-3: #181e2a; --bg-4: #1e2535;
      --border: rgba(148,180,220,0.09); --border-hi: rgba(148,180,220,0.18);
      --cyan: #4fc3f7; --cyan-dim: rgba(79,195,247,0.10);
      --amber: #e8a048; --amber-dim: rgba(232,160,72,0.10);
      --pink: #f06292; --pink-dim: rgba(240,98,146,0.10);
      --green: #4dd0a8; --green-dim: rgba(77,208,168,0.10);
      --text: #e4e8ef; --lead: #ccd6e0; --tagline: #b8c4d0;
      --prose: #b0bcc9; --muted: #7a8799; --subdued: #5a6778;
      --mono: 'IBM Plex Mono', monospace;
      --display: 'Bricolage Grotesque', sans-serif;
      --body: 'DM Sans', sans-serif;
    }
    body { background: var(--bg); color: var(--text); font-family: var(--body); font-size: 16px; line-height: 1.7; }
    nav { position: fixed; top: 0; left: 0; right: 0; z-index: 100; display: flex; justify-content: space-between; align-items: center; padding: 0 48px; height: 60px; background: rgba(13,16,20,0.90); backdrop-filter: blur(16px); border-bottom: 0.5px solid var(--border); }
    .nav-logo { font-family: var(--mono); font-size: 12px; font-weight: 500; color: var(--cyan); letter-spacing: 0.12em; text-decoration: none; }
    .nav-links { display: flex; gap: 36px; list-style: none; }
    .nav-links a { font-family: var(--mono); font-size: 11px; color: var(--muted); text-decoration: none; letter-spacing: 0.08em; transition: color 0.2s; }
    .nav-links a:hover { color: var(--text); }
    .page-outer { padding-top: 60px; }
    .child-page { padding: 80px 48px; max-width: 800px; margin: 0 auto; }
    .page-label { font-family: var(--mono); font-size: 10px; color: var(--cyan); letter-spacing: 0.2em; text-transform: uppercase; margin-bottom: 40px; display: flex; align-items: center; gap: 10px; }
    .page-label::before { content: ''; display: inline-block; width: 20px; height: 0.5px; background: var(--cyan); opacity: 0.5; }
    .child-heading { font-family: var(--display); font-size: clamp(28px, 3.5vw, 42px); font-weight: 500; letter-spacing: -0.02em; line-height: 1.15; color: var(--text); margin-bottom: 24px; }
    .child-meta { font-family: var(--mono); font-size: 11px; color: var(--muted); letter-spacing: 0.06em; margin-bottom: 32px; }
    .child-body p { font-size: 16px; color: var(--prose); line-height: 1.85; margin-bottom: 22px; }
    .child-body p:first-child { font-size: 19px; font-weight: 300; color: var(--lead); line-height: 1.75; }
    .child-body .pull { font-family: var(--display); font-size: 22px; font-weight: 300; color: var(--cyan); line-height: 1.5; border-left: 2px solid var(--cyan); padding-left: 20px; margin: 32px 0; opacity: 0.85; }
    .child-body ul { margin: 0 0 22px 20px; color: var(--prose); line-height: 1.7; }
    .child-body ol { margin: 0 0 22px 20px; color: var(--prose); line-height: 1.7; }
    .child-body h2 { font-family: var(--display); font-size: 24px; font-weight: 500; letter-spacing: -0.01em; line-height: 1.3; color: var(--text); margin: 44px 0 14px; }
    .child-body h3 { font-family: var(--display); font-size: 18px; font-weight: 500; line-height: 1.35; color: var(--lead); margin: 28px 0 10px; }
    .child-body li { margin-bottom: 6px; }
    .child-body blockquote { border-left: 2px solid var(--cyan); padding-left: 20px; margin: 22px 0; color: var(--lead); }
    .chip-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
    .skill-chip { font-family: var(--mono); font-size: 10px; color: var(--muted); border: 0.5px solid var(--border-hi); border-radius: 3px; padding: 4px 10px; letter-spacing: 0.04em; }
    .outcome-chip { font-family: var(--mono); font-size: 10px; color: var(--amber); background: var(--amber-dim); border: 0.5px solid rgba(232,160,72,0.2); border-radius: 3px; padding: 4px 10px; letter-spacing: 0.04em; }
    .stack-chip { font-family: var(--mono); font-size: 10px; color: var(--green); border: 0.5px solid rgba(77,208,168,0.2); border-radius: 3px; padding: 4px 10px; letter-spacing: 0.04em; }
    .learnings-box { margin: 32px 0; padding: 20px 24px; border: 0.5px solid var(--border); border-radius: 6px; background: var(--bg-2); font-family: var(--mono); font-size: 13px; color: var(--prose); line-height: 1.7; }
    .learnings-box-label { font-size: 10px; color: var(--subdued); letter-spacing: 0.14em; text-transform: uppercase; margin-bottom: 12px; }
    .back-link { display: inline-block; font-family: var(--mono); font-size: 11px; color: var(--muted); text-decoration: none; letter-spacing: 0.06em; margin-bottom: 32px; }
    .back-link:hover { color: var(--cyan); }
    footer { background: var(--bg); border-top: 0.5px solid var(--border); padding: 24px 48px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }
    .footer-links { display: flex; flex-wrap: wrap; gap: 12px 28px; }
    .footer-links a { font-family: var(--mono); font-size: 11px; color: var(--subdued); text-decoration: none; letter-spacing: 0.06em; transition: color 0.2s; }
    .footer-links a:hover { color: var(--muted); }
    .footer-copy { font-family: var(--mono); font-size: 11px; color: var(--subdued); letter-spacing: 0.06em; }
    @media (max-width: 900px) { nav { padding: 0 24px; } .nav-links { gap: 24px; } }
    @media (max-width: 680px) { .child-page { padding: 56px 20px; } footer { padding: 20px; } }


    /* ── Mobile nav / hamburger ─────────────────────────────── */
    .nav-toggle {
      display: none;
      flex-direction: column;
      justify-content: space-between;
      width: 22px;
      height: 16px;
      background: none;
      border: none;
      cursor: pointer;
      padding: 0;
      z-index: 101;
    }
    .nav-toggle span {
      display: block;
      width: 100%;
      height: 1.5px;
      background: var(--muted);
      border-radius: 1px;
      transition: background 0.2s, transform 0.25s, opacity 0.2s;
      transform-origin: center;
    }
    .nav-toggle:hover span { background: var(--cyan); }
    #site-nav.nav-open .nav-toggle span:nth-child(1) { transform: translateY(7.25px) rotate(45deg); background: var(--cyan); }
    #site-nav.nav-open .nav-toggle span:nth-child(2) { opacity: 0; }
    #site-nav.nav-open .nav-toggle span:nth-child(3) { transform: translateY(-7.25px) rotate(-45deg); background: var(--cyan); }
    #site-nav.nav-open .nav-links { display: flex; }
    @media (max-width: 768px) {
      .nav-toggle { display: flex; }
      .nav-links {
        display: none;
        flex-direction: column;
        position: absolute;
        top: 60px;
        left: 0; right: 0;
        background: rgba(13,16,20,0.97);
        backdrop-filter: blur(20px);
        border-bottom: 0.5px solid var(--border);
        padding: 16px 0 24px;
        gap: 0;
        list-style: none;
      }
      .nav-links li { width: 100%; }
      .nav-links a {
        display: block;
        padding: 12px 24px;
        font-size: 12px;
        letter-spacing: 0.12em;
        color: var(--muted);
        text-decoration: none;
        transition: color 0.2s, background 0.2s;
      }
      .nav-links a:hover {
        color: var(--cyan);
        background: var(--cyan-dim);
      }
    }

"""

# Result figures and step diagrams, used by product pages that have them
PRODUCT_CSS = """    .results { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 12px; }
    .result { background: var(--bg-2); border: 0.5px solid var(--border); border-radius: 6px; padding: 20px; font-size: 14px; line-height: 1.55; color: var(--prose); }
    .result strong { display: block; font-family: var(--display); font-size: 24px; font-weight: 500; line-height: 1.25; letter-spacing: -0.01em; color: var(--cyan); }
    .flow-label { font-family: var(--mono); font-size: 11px; color: var(--muted); letter-spacing: 0.06em; margin: 24px 0 12px; }
    .flow { display: flex; align-items: stretch; list-style: none; }
    .child-body .flow { margin: 0; }
    .child-body .flow li { position: relative; flex: 1 1 0; min-width: 0; margin: 0 28px 0 0; padding: 16px 14px; background: var(--bg-2); border: 0.5px solid var(--border-hi); border-radius: 6px; font-size: 13px; line-height: 1.5; color: var(--muted); }
    .child-body .flow li:last-child { margin-right: 0; }
    .flow strong { display: block; font-family: var(--display); font-size: 15px; font-weight: 500; line-height: 1.3; color: var(--text); margin-bottom: 4px; }
    .flow li:not(:last-child)::after { content: '→'; position: absolute; top: 50%; right: -28px; width: 28px; text-align: center; transform: translateY(-50%); color: var(--cyan); font-family: var(--mono); font-size: 15px; }
    @media (max-width: 680px) {
      .results { grid-template-columns: 1fr; }
      .flow { flex-direction: column; }
      .child-body .flow li { margin: 0 0 30px; }
      .child-body .flow li:last-child { margin-bottom: 0; }
      .flow li:not(:last-child)::after { content: '↓'; top: auto; bottom: -30px; right: 0; left: 0; width: auto; height: 30px; line-height: 30px; transform: none; }
    }
"""

NAV_HTML = """  <nav id="site-nav">
    <a class="nav-logo" href="/">LAFVING.COM</a>
    <ul class="nav-links">
      <li><a href="/pages/work.html">work</a></li>
      <li><a href="/pages/talks.html">talks</a></li>
      <li><a href="/pages/writing.html">writing</a></li>
      <li><a href="/pages/about.html">about</a></li>
    </ul>
    <button class="nav-toggle" aria-label="Toggle menu" aria-expanded="false">
      <span></span><span></span><span></span>
    </button>
  </nav>"""

FOOTER_HTML = """  <footer>
    <div class="footer-copy">&copy; <span id="year">2026</span> Brandon Lafving</div>
    <div class="footer-links">
      <a href="mailto:brandon@lafving.com">brandon@lafving.com</a>
    </div>
  </footer>
  <script>document.getElementById('year').textContent = new Date().getFullYear();</script>
  <script>
    (function () {
      var nav    = document.getElementById('site-nav');
      var toggle = nav.querySelector('.nav-toggle');
      var links  = nav.querySelectorAll('.nav-links a');
      toggle.addEventListener('click', function () {
        var open = nav.classList.toggle('nav-open');
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      links.forEach(function (a) {
        a.addEventListener('click', function () {
          nav.classList.remove('nav-open');
          toggle.setAttribute('aria-expanded', 'false');
        });
      });
    })();
  </script>"""

# Favicons, theme colour and fonts, shared by every page
HEAD_HTML = """  <!-- Favicon -->
  <link rel="icon" type="image/x-icon" href="/favicon/favicon.ico" />
  <link rel="icon" type="image/png" sizes="16x16" href="/favicon/favicon-16.png" />
  <link rel="icon" type="image/png" sizes="32x32" href="/favicon/favicon-32.png" />
  <link rel="icon" type="image/png" sizes="48x48" href="/favicon/favicon-48.png" />
  <link rel="icon" type="image/png" sizes="64x64" href="/favicon/favicon-64.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="/favicon/favicon-180.png" />
  <link rel="apple-touch-icon" sizes="128x128" href="/favicon/favicon-128.png" />
  <link rel="icon" type="image/png" sizes="512x512" href="/favicon/favicon-512.png" />
  <meta name="theme-color" content="#0b0f15" />
  <link rel="stylesheet" href="/fonts.css" />
"""

def parse_md(filepath):
    """Parse a markdown file and return (frontmatter_dict, body_lines)."""
    with open(filepath) as f:
        content = f.read()
    lines = content.strip().split('\n')
    fm = {}
    body_start = 0
    in_fm = False
    fm_lines = []
    for i, line in enumerate(lines):
        if line.strip() == '---':
            if not in_fm:
                in_fm = True
                continue
            else:
                body_start = i + 1
                break
        if in_fm:
            fm_lines.append(line)
    try:
        fm = yaml.safe_load('\n'.join(fm_lines))
    except Exception:
        fm = {}
    body = '\n'.join(lines[body_start:]) if body_start < len(lines) else ""
    return fm, body


def md_to_html(md_text):
    """Convert markdown body to HTML. Strips leading # heading (page <h1> title already set)."""
    if not md_text:
        return ""
    lines = md_text.strip().split('\n')
    # Strip leading blank lines
    while lines and not lines[0].strip():
        lines.pop(0)
    # Strip leading # heading — redundant with the <h1> page title
    if lines and lines[0].startswith('# '):
        lines.pop(0)
        while lines and not lines[0].strip():
            lines.pop(0)
    clean_md = '\n'.join(lines)
    # Convert markdown -> HTML
    html = markdown.markdown(clean_md, extensions=['fenced_code', 'tables', 'nl2br'])
    # Links in the site's cyan instead of the browser's default blue
    return re.sub(r'<a href="([^"]*)"', r'<a href="\1" style="color:var(--cyan);"', html)


def generate_product_page(fm, body):
    """Generate a product child page."""
    name = fm.get('name', 'Product')
    org = fm.get('org', '')
    date_start = fm.get('date_start', '')
    date_end = fm.get('date_end', 'Present')
    accent = fm.get('accent', 'cyan')
    skills = fm.get('skills', [])
    outcomes = fm.get('outcomes', [])

    accent_class = f"accent-{accent}" if accent in ['cyan','amber','pink','green'] else 'accent-cyan'

    skills_html = ""
    if skills:
        chips = " ".join(f'<span class="skill-chip">{s}</span>' for s in skills)
        skills_html = f'<div class="chip-row">{chips}</div>'

    outcomes_html = ""
    if outcomes:
        chips = " ".join(f'<span class="outcome-chip">{o}</span>' for o in outcomes)
        outcomes_html = f'<div class="chip-row">{chips}</div>'

    meta = f"{org} &nbsp;·&nbsp; {date_start} – {date_end}"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name} — Products | Brandon Lafving</title>
{HEAD_HTML}  <style>
{CSS}{PRODUCT_CSS}  </style>
</head>
<body>
{NAV_HTML}
  <div class="page-outer">
    <div class="child-page">
      <a href="/pages/products.html" class="back-link">← products</a>
      <p class="page-label">product</p>
      <h1 class="child-heading">{name}</h1>
      <div class="child-meta">{meta}</div>
      <div class="child-body">
{md_to_html(body)}
      </div>
      <div class="chip-row" style="margin-top:32px;">
        {skills_html}
      </div>
{f'<div class="chip-row">' + ''.join(f'<span class="outcome-chip">{o}</span>' for o in outcomes) + '</div>' if outcomes else ''}
    </div>
  </div>
{FOOTER_HTML}
</body>
</html>"""
    return page


def generate_project_page(fm, body):
    """Generate a project child page."""
    name = fm.get('name', 'Project')
    org = fm.get('org', '')
    date_start = fm.get('date_start', '')
    date_end = fm.get('date_end', 'Present')
    role = fm.get('role', '')
    skills = fm.get('skills', [])
    outcomes = fm.get('outcomes', [])

    role_html = f'<div style="color:var(--amber);font-family:var(--mono);font-size:11px;margin-bottom:8px;">{role}</div>' if role else ""

    skills_html = ""
    if skills:
        chips = " ".join(f'<span class="skill-chip">{s}</span>' for s in skills)
        skills_html = f'<div class="chip-row">{chips}</div>'

    outcomes_html = ""
    if outcomes:
        chips = " ".join(f'<span class="outcome-chip">{o}</span>' for o in outcomes)
        outcomes_html = f'<div class="chip-row">{chips}</div>'

    meta = f"{org} &nbsp;·&nbsp; {date_start} – {date_end}"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name} — Projects | Brandon Lafving</title>
{HEAD_HTML}  <style>
{CSS}  </style>
</head>
<body>
{NAV_HTML}
  <div class="page-outer">
    <div class="child-page">
      <a href="/pages/projects.html" class="back-link">← projects</a>
      <p class="page-label">project</p>
      <h1 class="child-heading">{name}</h1>
      <div class="child-meta">{meta}</div>
      {role_html}
      <div class="child-body">
{md_to_html(body)}
      </div>
      <div class="chip-row" style="margin-top:32px;">
        {skills_html}
      </div>
{outcomes_html}
    </div>
  </div>
{FOOTER_HTML}
</body>
</html>"""
    return page


def generate_talk_page(fm, body):
    """Generate a talk child page."""
    title = fm.get('title', '')
    talk_type = fm.get('type', 'talk')
    date = fm.get('date', '')
    venue = fm.get('venue', '')
    featured = fm.get('featured', False)
    badge = fm.get('badge', '')

    badge_html = ""
    if badge:
        badge_class = f"badge-{badge}" if badge in ['featured','workshop'] else ''
        badge_html = f'<span class="talk-badge {badge_class}" style="margin-bottom:24px;display:inline-block;">{badge}</span>'

    meta = f"{date} &nbsp;·&nbsp; {talk_type} &nbsp;·&nbsp; {venue}"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Talks | Brandon Lafving</title>
{HEAD_HTML}  <style>
{CSS}  </style>
</head>
<body>
{NAV_HTML}
  <div class="page-outer">
    <div class="child-page">
      <a href="/pages/talks.html" class="back-link">← talks</a>
      <p class="page-label">talk</p>
      <h1 class="child-heading">{title}</h1>
      {badge_html}
      <div class="child-meta">{meta}</div>
      <div class="child-body">
{md_to_html(body)}
      </div>
    </div>
  </div>
{FOOTER_HTML}
</body>
</html>"""
    return page


def generate_idea_page(fm, body):
    """Generate an idea child page."""
    title = fm.get('title', '')
    idea_type = fm.get('type', 'essay')
    status = fm.get('status', '')
    description = fm.get('description', '')

    type_map = {
        'essay': ('type-essay', 'Essay'),
        'experiment': ('type-exp', 'Experiment'),
        'product-idea': ('type-product', 'Product idea'),
        'research': ('type-research', 'Research'),
    }
    type_class, type_label = type_map.get(idea_type, ('type-essay', 'Essay'))

    status_display = f"// {status}" if status else ""

    desc_html = f'<div style="font-size:14px;color:var(--muted);font-family:var(--mono);letter-spacing:0.04em;margin-bottom:32px;line-height:1.7;">{description}</div>' if description else ""
    status_html = f'<div style="font-family:var(--mono);font-size:10px;color:var(--muted);letter-spacing:0.06em;margin-top:32px;">{status_display}</div>' if status else ""

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Ideas | Brandon Lafving</title>
{HEAD_HTML}  <style>
{CSS}  </style>
</head>
<body>
{NAV_HTML}
  <div class="page-outer">
    <div class="child-page">
      <a href="/pages/ideas.html" class="back-link">← ideas</a>
      <p class="page-label">idea</p>
      <div class="idea-type {type_class}" style="margin-bottom:12px;">{type_label}</div>
      <h1 class="child-heading">{title}</h1>
      {desc_html}
      <div class="child-body">
{md_to_html(body)}
      </div>
{status_html}
    </div>
  </div>
{FOOTER_HTML}
</body>
</html>"""
    return page


def generate_story_page(fm, body):
    """Generate a story child page."""
    title = fm.get('title', '')
    subject = fm.get('subject', 'self')
    era = fm.get('era', '')
    timeframe = fm.get('timeframe', '')
    tags = fm.get('tags', [])

    era_label = era if era else (timeframe if timeframe else '')
    meta_parts = []
    if era_label:
        meta_parts.append(era_label.title())
    if subject:
        meta_parts.append(subject.title())
    meta = " &nbsp;·&nbsp; ".join(meta_parts)

    tags_html = ""
    if tags:
        tag_chips = " ".join(f'<span class="story-tag">{t}</span>' for t in tags)
        tags_html = f'<div class="story-tags">{tag_chips}</div>'

    story_type = "biography" if subject == 'self' else "essay"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} — Stories | Brandon Lafving</title>
{HEAD_HTML}  <style>
{CSS}    .story-tag {{ font-family: var(--mono); font-size: 9px; color: var(--cyan); opacity: 0.6; letter-spacing: 0.06em; }}
    .story-tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; }}
  </style>
</head>
<body>
{NAV_HTML}
  <div class="page-outer">
    <div class="child-page">
      <a href="/pages/stories.html" class="back-link">← stories</a>
      <p class="page-label">story</p>
      <h1 class="child-heading">{title}</h1>
      <div class="child-meta">{meta}</div>
      <div class="child-body">
{md_to_html(body)}
      </div>
      {tags_html}
    </div>
  </div>
{FOOTER_HTML}
</body>
</html>"""
    return page


def generate_prototype_page(fm, body):
    """Generate a prototype child page."""
    name = fm.get('name', 'Prototype')
    kind = fm.get('kind', 'tool')
    status = fm.get('status', '')
    description = fm.get('description', '')
    stack = fm.get('stack', [])
    learnings = fm.get('learnings', '')

    status_display = f"// {status}" if status else ""

    stack_html = ""
    if stack:
        chips = " ".join(f'<span class="stack-chip">{s}</span>' for s in stack)
        stack_html = f'<div class="chip-row">{chips}</div>'

    learnings_html = ""
    if learnings:
        learnings_html = f'''      <div class="learnings-box">
        <div class="learnings-box-label">Learnings</div>
        {learnings}
      </div>'''

    meta = f"{kind} &nbsp;·&nbsp; {status_display}"

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{name} — Prototypes | Brandon Lafving</title>
{HEAD_HTML}  <style>
{CSS}  </style>
</head>
<body>
{NAV_HTML}
  <div class="page-outer">
    <div class="child-page">
      <a href="/pages/prototypes.html" class="back-link">← prototypes</a>
      <p class="page-label">prototype</p>
      <h1 class="child-heading">{name}</h1>
      <div class="child-meta">{meta}</div>
      <div class="child-body">
{md_to_html(body)}
      </div>
      {stack_html}
{learnings_html}
    </div>
  </div>
{FOOTER_HTML}
</body>
</html>"""
    return page


# --- Run generation ---

collections = {
    "products": {
        "dir": "product",
        "folder": "products",
        "generator": generate_product_page,
    },
    "projects": {
        "dir": "project",
        "folder": "projects",
        "generator": generate_project_page,
    },
    "talks": {
        "dir": "talk",
        "folder": "talks",
        "generator": generate_talk_page,
    },
    "ideas": {
        "dir": "idea",
        "folder": "ideas",
        "generator": generate_idea_page,
    },
    "stories": {
        "dir": "story",
        "folder": "stories",
        "generator": generate_story_page,
    },
    "prototypes": {
        "dir": "prototype",
        "folder": "prototypes",
        "generator": generate_prototype_page,
    },
}



def load_add_meta():
    """scripts/add-meta.py has a hyphen in its name, so import it by path."""
    spec = importlib.util.spec_from_file_location("add_meta", pathlib.Path(__file__).with_name("add-meta.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def visible_text(page):
    page = re.sub(r"<(style|script)>.*?</\1>", "", page, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pages", nargs="*", help="pages to write, as type/slug (story/at-wharton)")
    parser.add_argument("--all", action="store_true", help="write every page that already exists")
    args = parser.parse_args()
    add_meta = load_add_meta()

    built = {}
    for config in collections.values():
        for src in sorted(pathlib.Path(SITEMAP, config["folder"]).glob("*.md")):
            if src.name == "template.md":
                continue
            name = f"{config['dir']}/{src.stem}"
            fm, body = parse_md(src)
            if not fm:
                sys.exit(f"{src}: no frontmatter (the block between --- lines); see template.md")
            built[name] = add_meta.apply(f"pages/{name}.html", config["generator"](fm, body))

    unknown = [p for p in args.pages if p not in built]
    if unknown:
        sys.exit(f"No Markdown source for: {', '.join(unknown)}")

    for name, page in built.items():
        out = pathlib.Path(PAGES, f"{name}.html")
        old = out.read_text(encoding="utf-8") if out.exists() else None
        if page == old:
            continue
        kind = "new page" if old is None else "text differs" if visible_text(page) != visible_text(old) else "markup only"
        if name in args.pages or (args.all and old is not None):
            out.write_text(page, encoding="utf-8")
            print(f"wrote    {name}  ({kind})")
            if old is None:
                print("         also link it from its parent page and add it to sitemap.xml")
        else:
            print(f"differs  {name}  ({kind})")


if __name__ == "__main__":
    main()
