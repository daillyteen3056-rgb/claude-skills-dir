"""Static site generator — pure HTML, zero JS build step.

Reads `../data/skills.json`, writes a complete static site into `dist/`:
- index.html          — homepage with featured + browse
- skills/<slug>/      — detail page per skill
- category/<cat>/     — category index
- tag/<tag>/          — tag index
- compare/<a>-vs-<b>/ — pSEO compare pages (top N)
- sitemap.xml         — all URLs
- robots.txt          — crawl rules
- rss.xml             — feed
- data/skills.json    — mirrored for public API use

Run: `python build.py`
"""
from __future__ import annotations

import html
from collections import Counter
import itertools
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
PROJECT = ROOT.parent
DATA = PROJECT / "data" / "skills.json"
OUT = ROOT / "dist"
MIN_TAG_INDEX = 15
OWN_SKILLS = {"skill-doctor", "humblebrag", "polymarket-brief"}  # our own skills: always indexable, even with 0 stars
_ORPHAN_NOINDEX_TAGS = {'trae-work-skill', 'hermes-skills', 'qoder-skills', 'qwen-skill', 'qwen-skills', 'trae-skill', 'doubao-skill', 'doubao-skills', 'qoder-skill'}  # tags with fewer skills get noindex + stay out of sitemap (3 left ~280 thin tag pages)

SITE_NAME = os.environ.get("SITE_NAME", "SkillNest")
SITE_URL = os.environ.get("SITE_URL", "https://skillnest.dev").rstrip("/")
SITE_TAGLINE = "The directory for Claude Code skills, plugins, and agents"

# Search engine verification tokens (safe to be public — they only prove ownership)
GOOGLE_VERIFY = os.environ.get("GOOGLE_VERIFY", "_tu33hAptmiDtcn1xUiAldSyNKXh0X5iY3rWDHwvHEc")
BING_VERIFY = os.environ.get("BING_VERIFY", "")
YANDEX_VERIFY = os.environ.get("YANDEX_VERIFY", "")

# Monetization — Gumroad pack (sponsored CTA across the site)
GUMROAD_URL = os.environ.get("GUMROAD_URL", "https://skillnestdev.gumroad.com/l/wapct")
GUMROAD_TITLE = "Claude Code Skills Pack"
GUMROAD_PRICE = "$19"
GUMROAD_PITCH = "6 ready-to-use Claude Code skills for tests, commits, PR write-ups, docstrings, .env files and Dockerfiles. One-time buy, free updates through Nov 2027."


def gumroad_url(placement: str) -> str:
    """Append UTM params for attribution."""
    sep = "&" if "?" in GUMROAD_URL else "?"
    return f"{GUMROAD_URL}{sep}utm_source=skillnest&utm_medium=directory&utm_campaign={placement}"
SITE_DESC = (
    "Discover hundreds of open-source skills, plugins, and agents for Claude Code. "
    "Browse by category — document processing, charts, research, automation, security. "
    "Install any skill in one command."
)

CSS = """
:root{--bg:#0a0a0f;--fg:#e8eaed;--muted:#9aa0a6;--accent:#a78bfa;--card:#14141c;--border:#22222e;--chip:#1e1e2a}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font:16px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--fg)}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1120px;margin:0 auto;padding:0 20px}
nav{background:#0a0a0f;border-bottom:1px solid var(--border);padding:16px 0;position:sticky;top:0;z-index:10;backdrop-filter:blur(8px)}
nav .wrap{display:flex;gap:22px;align-items:center}
nav .brand{font-weight:800;color:#fff;font-size:17px}
nav a{color:var(--muted);font-weight:500}
nav a:hover{color:#fff;text-decoration:none}
nav .spacer{flex:1}
.hero{padding:80px 0 50px}
.hero h1{font-size:clamp(32px,5vw,56px);line-height:1.08;letter-spacing:-.02em;font-weight:800;color:#fff;margin-bottom:18px}
.hero h1 span{background:linear-gradient(135deg,#7dd3fc,#a78bfa,#f472b6);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{font-size:18px;color:var(--muted);max-width:640px;margin-bottom:28px}
.hero .stats{display:flex;gap:28px;color:var(--muted);font-size:14px;flex-wrap:wrap}
.hero .stats b{color:#fff;font-size:22px;display:block}
.search{margin:24px 0 0;display:flex;gap:10px}
.search input{flex:1;min-width:0;background:var(--card);border:1px solid var(--border);color:var(--fg);padding:14px 16px;border-radius:10px;font-size:16px}
.topics{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 22px}.topics a{background:var(--card);border:1px solid var(--border);border-radius:20px;padding:6px 12px;font-size:14px;color:var(--fg)}.topics a:hover{border-color:var(--accent);text-decoration:none}
.m-only{display:none}
.long h2{margin:30px 0 10px;line-height:1.3}.long h3{margin:20px 0 6px;color:#fff;font-size:17px}.long table th,.long table td{border:1px solid var(--border);padding:8px 10px;text-align:left;vertical-align:top}.long ul,.long ol{margin:8px 0 14px 20px}
.search input:focus{outline:none;border-color:var(--accent)}
section{padding:40px 0}
h2{font-size:28px;font-weight:700;color:#fff;margin-bottom:20px;letter-spacing:-.01em}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:20px;transition:border-color .15s,transform .15s}
.card:hover{border-color:var(--accent);transform:translateY(-2px)}
.card h3{font-size:17px;color:#fff;margin-bottom:6px;font-weight:600}
.card h3 a{color:inherit}
.card h3 a:hover{color:var(--accent);text-decoration:none}
.card p{color:var(--muted);font-size:14px;margin-bottom:12px;min-height:40px}
.card .meta{display:flex;gap:12px;font-size:12px;color:var(--muted);align-items:center;flex-wrap:wrap}
.chip{display:inline-block;padding:3px 10px;background:var(--chip);border-radius:20px;font-size:12px;color:var(--muted)}
.chip.featured{background:#3a2c56;color:#c8b3ff}
.breadcrumb{color:var(--muted);font-size:13px;margin-bottom:16px}
.breadcrumb a{color:var(--muted)}
.breadcrumb a:hover{color:var(--accent);text-decoration:none}
.detail{display:grid;grid-template-columns:1fr 280px;gap:40px;padding:40px 0}
@media(max-width:800px){.detail{grid-template-columns:1fr}}
@media(max-width:800px){.m-only{display:flex}}
@media(max-width:700px){.detail h1{font-size:30px;line-height:1.2}nav{padding:0;position:static}nav:after{content:'';position:absolute;right:0;top:0;bottom:0;width:36px;background:linear-gradient(90deg,transparent,#0a0a0f);pointer-events:none}nav{position:relative}.card p{min-height:0}.topics{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;margin-right:-20px;padding-right:20px}.topics::-webkit-scrollbar{display:none}.topics a{flex:none}nav .wrap{flex-wrap:nowrap;overflow-x:auto;gap:18px;white-space:nowrap;scrollbar-width:none;-webkit-overflow-scrolling:touch}nav .wrap::-webkit-scrollbar{display:none}nav a{font-size:14px;padding:13px 0;flex:none}nav .brand{font-size:16px}nav .spacer{display:none}.hero{padding:36px 0 28px}.hero p{font-size:16px}section{padding:28px 0}h2{font-size:23px}.card{padding:16px}.card h3 a,.tags a,footer a{display:inline-block;padding:3px 0}.detail>*,.grid>*{min-width:0}pre,code{max-width:100%}pre{overflow-x:auto}p,li,h1,h2,h3,.crumbs{overflow-wrap:anywhere}table{display:block;overflow-x:auto}}
.detail h1{font-size:40px;color:#fff;margin-bottom:10px;letter-spacing:-.02em}
.detail .short{font-size:18px;color:var(--muted);margin-bottom:28px}
.detail .long{font-size:16px;color:var(--fg);line-height:1.7;margin-bottom:28px}
.detail .section-h{font-size:14px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin:28px 0 10px;font-weight:600}
.detail code{background:var(--card);padding:2px 6px;border-radius:4px;font-size:14px;color:#f472b6}
.detail pre{background:var(--card);padding:16px;border-radius:8px;overflow-x:auto;border:1px solid var(--border);margin:8px 0}
.detail pre code{background:none;padding:0;color:var(--fg)}
.sidebar{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:20px;height:fit-content;position:sticky;top:80px}
.sidebar .row{display:flex;justify-content:space-between;padding:8px 0;font-size:14px;border-bottom:1px solid var(--border)}
.sidebar .row:last-child{border-bottom:none}
.detail>*,.grid>*{min-width:0}.detail pre{max-width:100%}blockquote,.long,.short{overflow-wrap:anywhere}
.inst{margin:10px 0 18px}.inst-h{display:flex;gap:10px;align-items:center;justify-content:space-between;font-size:14px;color:#fff}
.sidebar .row span:first-child{color:var(--muted)}
.sidebar .row span:last-child{color:#fff;font-weight:500}
.sidebar .cta{display:block;background:#fff;color:#000;padding:12px 16px;border-radius:8px;font-weight:600;margin-top:16px;text-align:center;font-size:14px}
.sidebar .cta:hover{background:#eee;text-decoration:none}
.related{margin-top:48px}
footer{border-top:1px solid var(--border);padding:40px 0;color:var(--muted);font-size:14px;margin-top:60px}
footer .wrap{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:16px}
.tag-cloud{display:flex;flex-wrap:wrap;gap:8px}
.tag-cloud a{display:inline-block;padding:6px 12px;background:var(--card);border:1px solid var(--border);border-radius:20px;font-size:13px;color:var(--muted)}
.tag-cloud a:hover{color:#fff;border-color:var(--accent);text-decoration:none;background:var(--chip)}
.promo{background:linear-gradient(135deg,#1e1033,#2a1a4a);border:1px solid #4a2e7a;border-radius:14px;padding:28px;margin:28px 0;display:flex;align-items:center;gap:24px;flex-wrap:wrap}
.promo .body{flex:1;min-width:260px}
.promo .tag{display:inline-block;padding:3px 10px;background:#4a2e7a;color:#d6c3ff;border-radius:20px;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;margin-bottom:10px}
.promo h3{font-size:20px;color:#fff;margin-bottom:6px;font-weight:700}
.promo p{color:#b8a8d8;font-size:14px;margin:0}
.promo .btn{display:inline-block;background:#fff;color:#000;padding:12px 24px;border-radius:10px;font-weight:700;white-space:nowrap}
.promo .btn:hover{background:#eee;text-decoration:none}
.promo .btn b{color:#000;margin-left:6px}
.promo.compact{padding:18px;margin:16px 0;flex-direction:column;align-items:flex-start;text-align:left}
.promo.compact .btn{width:100%;text-align:center;margin-top:12px}


/* badge-box: per-skill README snippet UI (added for author outreach) */
.badge-box{background:var(--card);border:1px solid #22222d;border-radius:8px;padding:16px 18px;margin:24px 0 8px}
.badge-box p{margin:0 0 10px}
.badge-box .muted{color:var(--muted);font-size:13px;margin-top:12px}
.badge-box .snippet{margin:14px 0 8px}
.badge-box .snippet label{display:block;font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-bottom:6px}
.badge-box .snippet pre{background:#0a0a0f;border:1px solid #22222d;border-radius:6px;padding:10px 12px;margin:0 0 8px;overflow-x:auto;font-size:12.5px;line-height:1.5}
.badge-box .snippet code{display:block;white-space:pre;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:var(--fg);background:transparent;padding:0}
.badge-box .copy-btn{background:transparent;color:var(--accent);border:1px solid #333340;border-radius:5px;padding:5px 12px;font-size:12px;font-weight:600;cursor:pointer;transition:background .15s,border-color .15s}
.badge-box .copy-btn:hover{background:#1a1a24;border-color:var(--accent)}

.featured{color:var(--muted);font-size:14px;margin:4px 0 16px}.featured a{color:var(--accent);text-decoration:none}.featured a:hover{text-decoration:underline}

.cmp-scroll{overflow-x:auto}.cmp-table{width:100%;border-collapse:collapse;margin:8px 0 20px;font-size:14px}.cmp-table th,.cmp-table td{border:1px solid #22222d;padding:8px 10px;text-align:left;vertical-align:top}.cmp-table tr th:first-child{color:var(--muted);font-weight:500;width:22%}.cmp-verdict{margin:6px 0 18px;padding-left:20px}.cmp-verdict li{margin:4px 0}.cmp pre{background:#0a0a0f;border:1px solid #22222d;border-radius:6px;padding:10px 12px;overflow-x:auto}
"""


def esc(s: str | None) -> str:
    return html.escape(s or "", quote=True)


def layout(title: str, description: str, body: str, canonical: str, extra_head: str = "", noindex: bool = False) -> str:
    _d = " ".join(description.split())
    if len(_d) > 155:  # end on a full sentence if possible, else a whole word, never half a word
        _cut = _d[:155]
        _end = _cut.rfind(". ")
        _d = _cut[:_end + 1] if _end >= 100 else _d[:154].rsplit(" ", 1)[0].rstrip(",;:-—") + "…"
    desc = esc(_d)
    canon = f"{SITE_URL}{canonical}"
    robots_val = "noindex,follow" if noindex else "index,follow,max-image-preview:large"
    year = datetime.now().year
    verify_tags = []
    if GOOGLE_VERIFY:
        verify_tags.append(f'<meta name="google-site-verification" content="{esc(GOOGLE_VERIFY)}">')
    if BING_VERIFY:
        verify_tags.append(f'<meta name="msvalidate.01" content="{esc(BING_VERIFY)}">')
    if YANDEX_VERIFY:
        verify_tags.append(f'<meta name="yandex-verification" content="{esc(YANDEX_VERIFY)}">')
    verify_html = "\n".join(verify_tags)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="impact-site-verification" value="98af9c23-0975-4d36-afdc-74269a679b58">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="{robots_val}">
{verify_html}
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta name="twitter:card" content="summary_large_image">
<meta property="og:image" content="{SITE_URL}/og.png">
<meta name="twitter:image" content="{SITE_URL}/og.png">
<meta name="theme-color" content="#0a0a0f">
<link rel="icon" type="image/svg+xml" href='data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="%23a78bfa"/><text x="32" y="44" font-family="sans-serif" font-size="32" font-weight="800" fill="white" text-anchor="middle">C</text></svg>'>
<link rel="alternate" type="application/rss+xml" title="New Claude Code skills" href="/new/feed.xml">
<style>{CSS}</style>
{extra_head}
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_CLIENT}" crossorigin="anonymous"></script>
<script>(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);}})(window,document,'script','dataLayer','GTM-NV5B9DJX');</script>
  <script type="text/javascript">(function(i,m,p,a,c,t){{c.ire_o=p;c[p]=c[p]||function(){{(c[p].a=c[p].a||[]).push(arguments)}};t=a.createElement(m);var z=a.getElementsByTagName(m)[0];t.async=1;t.src=i;z.parentNode.insertBefore(t,z)}})('https://utt.impactcdn.com/P-A8337001-7bd4-489a-a950-f8a5611e714d1.js','script','impactStat',document,window);impactStat('transformLinks');impactStat('trackImpression');</script>
</head>
<body>
<nav><div class="wrap">
<a class="brand" href="/">⬢ {SITE_NAME}</a>
<a href="/">Browse</a>
<a href="/category/development/">Categories</a>
<a href="/new/">New</a>
<a href="/best/">Best skills</a>
<a href="/tools/skill-md-validator/">Validator</a>
<a href="/tools/pagesnap/">PageSnap</a>
<a href="/safety/">Safety</a>
<a href="/blog/">Blog</a>
<a href="/submit/">Submit a skill</a>
<div class="spacer"></div>
<a href="https://github.com/skillnest-dev/claude-skills-dir" rel="noopener">GitHub</a>
</div></nav>
{body}
<footer><div class="wrap">
<div>© {year} {SITE_NAME} · Community directory, not affiliated with Anthropic</div>
<div><a href="/about/">About</a> · <a href="/privacy/">Privacy</a> · <a href="/safety/">Safety scan</a> · <a href="/badge/">Badge for authors</a> · <a href="/tools/pagesnap/">PageSnap</a> · <a href="/api/v1/skills.json">API</a> · <a href="/sitemap.xml">Sitemap</a> · <a href="/rss.xml">RSS</a></div>
</div></footer>
{COPY_JS}
</body>
</html>
"""


def shared_n(s: dict) -> int:
    """How many skills share this listing's GitHub stars (collection repo or several listings on one repo)."""
    return max(int((s.get("meta") or {}).get("skill_count") or 0), int(s.get("repo_listings") or 0))


def shared_note(s: dict) -> str:
    n = shared_n(s)
    if n <= 1:
        return ""
    return (f'<p style="font-size:13px;color:var(--muted);margin:6px 0 0">The {fmt_stars(s.get("stars"))} stars belong to the whole '
            f'repository, which holds {n} skills, not to this skill alone. Compare skills by what triggers them below.</p>')


def skill_card(s: dict) -> str:
    featured = '<span class="chip featured">★ Featured</span>' if s.get("featured") else ""
    has_scripts = bool((s.get("meta") or {}).get("has_scripts"))
    scripts_chip = '<span class="chip" title="Includes scripts — inspect source before installing">has scripts</span>' if has_scripts else ""
    repo_url = s.get("repo_url") or ""
    gh_link = f'<a href="{esc(repo_url)}" rel="noopener" style="margin-left:8px;font-size:12px;opacity:.85">GitHub &rarr;</a>' if repo_url else ""
    return f"""<article class="card">
<h3><a href="/skills/{esc(s['slug'])}/">{esc(s['name'])}</a></h3>
<p>{esc(s.get('short_description', ''))}</p>
<div class="meta">
  <span class="chip">{esc(s.get('category', 'other'))}</span>
  <span{' title="Stars for the whole repository, shared by every skill in it"' if shared_n(s) > 1 else ''}>{fmt_stars(s.get('stars'))} ★{' repo' if shared_n(s) > 1 else ''}</span>
  <span>by {esc(s['author'])}</span>
  {featured}
  {scripts_chip}
  {SV.chip(s)}
</div>
<div style="margin-top:10px;display:flex;align-items:center;flex-wrap:wrap;gap:4px">
<button type="button" data-cmd="{esc(install_cmd(s))}" style="font-size:12px;padding:4px 10px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:transparent;color:inherit;cursor:pointer">Copy install command</button>
{gh_link}
</div>
</article>"""


def jsonld_software_app(s: dict) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": s["name"],
        "url": f"{SITE_URL}/skills/{s['slug']}/",
        "description": s.get("long_description") or s.get("short_description", ""),
        "applicationCategory": "DeveloperApplication",
        "operatingSystem": "Cross-platform",
        "author": {"@type": "Person", "name": s["author"], "url": s.get("author_url")},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }
    if s.get("repo_url"):
        data["downloadUrl"] = s["repo_url"]
    m = s.get("meta") or {}
    if m.get("license") and m["license"] != "Other":
        data["license"] = f"https://spdx.org/licenses/{m['license']}.html"
    if m.get("pushed_at"):
        data["dateModified"] = m["pushed_at"]
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'

def promo_block_full() -> str:
    return f"""<a class="promo" href="{esc(gumroad_url('home'))}" target="_blank" rel="noopener sponsored" style="text-decoration:none">
<div class="body">
<span class="tag">Sponsored</span>
<h3>{esc(GUMROAD_TITLE)} — {esc(GUMROAD_PRICE)}</h3>
<p>{esc(GUMROAD_PITCH)}</p>
</div>
<span class="btn">Get the pack<b>→</b></span>
</a>"""


def promo_block_compact() -> str:
    return f"""<a class="promo compact" href="{esc(gumroad_url('skill-sidebar'))}" target="_blank" rel="noopener sponsored" style="text-decoration:none">
<span class="tag">Sponsored</span>
<h3 style="font-size:16px">Need the full pack?</h3>
<p>6 dev skills that auto-trigger in Claude Code. {esc(GUMROAD_PRICE)}.</p>
<span class="btn">View on Gumroad →</span>
</a>"""


HOME_TOPICS = [("seo", "SEO"), ("design", "Design"), ("video", "Video"), ("writing", "Writing"), ("marketing", "Marketing"),
               ("python", "Python"), ("react", "React"), ("research", "Research"), ("security", "Security"), ("testing", "Testing"),
               ("documents", "Docs & PDFs"), ("presentations", "Slides"), ("token-usage", "Save tokens"),
               ("finance", "Finance"), ("mcp", "MCP")]


def render_home(skills: list[dict]) -> str:
    featured = [s for s in skills if s.get("featured")][:6]
    featured_slugs = {s["slug"] for s in featured}
    all_skills = [s for s in sorted(skills, key=lambda x: -(x.get("stars") or 0)) if s["slug"] not in featured_slugs][:30]
    categories = sorted({s.get("category", "other") for s in skills})
    tags = sorted({t for s in skills for t in (s.get("tags") or [])})

    featured_html = "\n".join(skill_card(s) for s in featured)
    all_html = "\n".join(skill_card(s) for s in all_skills)
    cats_html = " ".join(
        f'<a href="/category/{esc(c)}/">{esc(c.replace("-", " ").title())}</a>'
        for c in categories
    )
    tags_html = " ".join(f'<a href="/tag/{esc(t)}/">{esc(t)}</a>' for t in [t for t, _n in Counter(t for s in skills for t in (s.get("tags") or [])).most_common(40)])

    _repo = esc("Listed repositories")
    _cmd_txt = ""
    _one_liner_risk = ("curl " in _cmd_txt or "wget " in _cmd_txt) and ("| sh" in _cmd_txt or "| bash" in _cmd_txt)
    _install_note = "Flags one-line remote shell pipe in install command — inspect before running." if _one_liner_risk else "Standard repository/folder install flow; inspect scripts before running."
    safety_html = (
        '<div class="section-h">Safety &amp; trust check</div>'
        '<ul>'
        f'<li><strong>Source:</strong> {_repo}</li>'
        '<li><strong>Automated guard:</strong> Passed blocklist check (no known cookie-stealer or blocked repo patterns).</li>'
        f'<li><strong>Install flow:</strong> {esc(_install_note)}</li>'
        '</ul>'
    )
    body = f"""<div class="wrap">
<section class="hero">
<h1>Every Claude Code skill,<br><span>one search away.</span></h1>
{SEARCH_HTML}
<div class="topics" aria-label="Best skills by topic">{"".join(f'<a href="/best/{t}/">{lbl}</a>' for t, lbl in HOME_TOPICS)}<a href="/best/">All topics →</a></div>
<p>{esc(SITE_DESC)}</p>
<div class="stats">
<div><b>{len(skills)}</b>skills indexed</div>
<div><b>{len(categories)}</b>categories</div>
<div><b>{len(tags)}</b>tags</div>
</div>
<p style="margin-top:18px;font-size:15px"><a href="/tools/pagesnap/">New: PageSnap</a>, a Chrome extension for full-page screenshots you can annotate and paste into Claude Code.</p>
</section>

<section>
<h2>Featured</h2>
<div class="grid">{featured_html}</div>
</section>

{promo_block_full()}

{new_home(skills)}

<section>
<h2>From the blog</h2>
<div class="tag-cloud">{blog_cloud()}</div>
</section>

<section>
<h2>Guides</h2>
<div class="tag-cloud">{guides_cloud(skills)}</div>
</section>

<section id="categories">
<h2>Categories</h2>
<div class="tag-cloud">{cats_html}</div>
</section>

<section>
<h2>More popular skills <span style="font-size:15px;color:var(--muted);font-weight:400">30 more of {len(skills)} · <a href="#categories">browse all by category</a></span></h2>
<div class="grid">{all_html}</div>
</section>

<section>
<h2>Popular tags</h2>
<div class="tag-cloud">{tags_html}</div>
</section>
</div>"""
    return layout(
        title=_trim_title(f"Claude Code Skills ({len(skills)})", f" | {SITE_NAME}", 65),
        description=SITE_DESC,
        body=body,
        canonical="/",
        extra_head=website_jsonld(),
    )


_BEST_MEMBERSHIP: dict[str, list[tuple[str, str]]] | None = None


def best_membership(all_skills: list[dict]) -> dict[str, list[tuple[str, str]]]:
    """skill slug -> [(best topic slug, label)] for every /best/ guide that lists it. Built once."""
    global _BEST_MEMBERSHIP
    if _BEST_MEMBERSHIP is None:
        _BEST_MEMBERSHIP = {}
        for topic, label, items in best_pages(all_skills):
            for it in items:
                _BEST_MEMBERSHIP.setdefault(it["slug"], []).append((topic, label))
    return _BEST_MEMBERSHIP


def quick_facts_html(s: dict, all_skills: list[dict]) -> str:
    """A short, data-driven summary unique to SkillNest: activity, what ships, safety scan result."""
    m = s.get("meta") or {}
    r = s.get("safety") or {}
    name, author = esc(s.get("name") or s["slug"]), esc(s.get("author") or "")
    stars = s.get("stars") or 0
    n = max(int(m.get("skill_count") or 0), 1)
    parts = [f"{name} is {'a collection of ' + str(n) + ' Claude Code skills' if n > 1 else 'a Claude Code skill'} by {author}"
             + (f", in a repository with {stars:,} GitHub stars" if stars else "")
             + (f" under the {esc(m['license'])} license" if m.get("license") else "") + "."]
    if m.get("pushed_at"):
        try:
            days = (datetime.now().date() - datetime.fromisoformat(str(m["pushed_at"])[:10]).date()).days
            parts.append("It is actively maintained, with a commit in the last month." if days <= 31
                         else f"The last commit was {days // 30} month{'s' if days >= 60 else ''} ago." if days < 365
                         else "It has not been updated for over a year, so check that it still works with current Claude Code.")
        except ValueError:
            pass
    v = r.get("verdict")
    if v in ("low", "review", "high"):
        ships = "ships scripts that run on your machine" if r.get("has_code") else "is instructions only, with no scripts"
        extra = []
        if r.get("hooks"):
            extra.append("installs hooks that run automatically")
        if r.get("mcp"):
            extra.append("bundles an MCP server")
        if r.get("hosts"):
            extra.append("contacts " + ", ".join(esc(h) for h in r["hosts"][:3]))
        sv = {"low": "found no risky patterns", "review": "flagged things worth reviewing before you install",
              "high": "matched high-risk patterns, so read the flagged lines first"}[v]
        clauses = [ships] + extra
        joined = clauses[0] if len(clauses) == 1 else ", ".join(clauses[:-1]) + " and " + clauses[-1]
        parts.append(f"It {joined}. Our automated <a href=\"#safety\">safety scan</a> {sv}.")
    topics = best_membership(all_skills).get(s["slug"]) or []
    if topics:
        parts.append("It ranks among the top picks for " + ", ".join(esc(l) for _t, l in topics[:3]) + ".")
    return '<p class="long" style="margin-bottom:8px">' + " ".join(parts) + "</p>"


def best_links_html(s: dict, all_skills: list[dict]) -> str:
    """Internal links from a skill page up to the /best/ guides it appears in."""
    topics = best_membership(all_skills).get(s["slug"]) or []
    if not topics:
        return ""
    links = " · ".join(
        f'<a href="/best/{t}/">Best Claude Code skills for {esc(label)}</a>' for t, label in topics[:4]
    )
    return f'<p class="featured">Featured in: {links}</p>'

def render_skill(s: dict, all_skills: list[dict]) -> str:
    # Related: indexable skills in the same category, closest by shared tags. A stable
    # per-page tie-break spreads links across many pages instead of always the top 3 by stars.
    _mytags = {t.lower() for t in (s.get("tags") or [])} - GENERIC_TAGS
    def _rel_key(x: dict):
        overlap = len(_mytags & ({t.lower() for t in (x.get("tags") or [])} - GENERIC_TAGS))
        spread = int(hashlib.md5((s["slug"] + "|" + x["slug"]).encode()).hexdigest()[:6], 16)
        return (-overlap, spread)
    _pool = [x for x in all_skills if x["slug"] != s["slug"] and x.get("category") == s.get("category")]
    related = sorted([x for x in _pool if not x.get("thin")], key=_rel_key)[:6]
    if len(related) < 3:
        related += sorted([x for x in _pool if x.get("thin")], key=lambda y: -(y.get("stars") or 0))[: 3 - len(related)]
    related_html = "\n".join(skill_card(r) for r in related) or "<p>No related skills.</p>"

    triggers = s.get("triggers") or []
    triggers_html = (
        "<ul>" + "".join(f"<li><code>{esc(t)}</code></li>" for t in triggers) + "</ul>"
        if triggers else "<p>No specific triggers listed.</p>"
    )

    cmd = install_cmd(s)
    install_block = (
        X.install_html(s, cmd)
        + "<p>Other ways to install: <a href='/blog/how-to-install-claude-skills/'>every install method</a> (GitHub, marketplace, ZIP, CLI). On Windows? Follow the <a href='/blog/install-claude-code-skills-windows/'>Windows install guide</a>. Using several agents? See <a href='/blog/install-agent-skills-cursor-codex-claude-code/'>3 ways to install a skill</a>. New to skills? Read the <a href='/blog/claude-code-skills-beginners-guide/'>beginner's guide</a>.</p>"
        "<p>Skill not loading? Check <a href='/blog/claude-code-skill-not-loading/'>10 common causes</a> or <a href='/tools/skill-md-validator/'>validate your SKILL.md</a>.</p>"
    )
    faq, faq_jsonld = faq_block(s, cmd)

    safety_html = SV.section(s)
    jsonld = jsonld_software_app(s) + faq_jsonld + breadcrumb_jsonld(s)
    body = f"""<div class="wrap">
<div class="detail">
<main>
<div class="breadcrumb">
<a href="/">Home</a> › <a href="/category/{esc(s.get('category', 'other'))}/">{esc(s.get('category', 'other').replace('-', ' ').title())}</a> › {esc(s['name'])}
</div>
<h1>{esc(s['name'])} <span style="font-weight:400;opacity:.6">· Claude Code skill</span></h1>
<p class="short">{esc(s.get('short_description', ''))}</p>
{best_links_html(s, all_skills)}
{X.glance_html(s)}
<div class="m-only" style="gap:10px;align-items:center;flex-wrap:wrap;margin:12px 0 0"><a style="background:#fff;color:#000;padding:10px 16px;border-radius:8px;font-weight:600;font-size:14px;text-decoration:none" href="{esc(s.get('repo_url', '#'))}" rel="noopener">View on GitHub →</a><span style="color:var(--muted);font-size:14px">{format(s.get('stars') or 0, ',')} ★ · by {esc(s['author'])}</span>{SV.chip(s)}</div>
{shared_note(s)}

<div class="section-h">When it triggers</div>
{X.triggers_html(s, triggers_html)}

<div class="section-h">Quick facts</div>
{quick_facts_html(s, all_skills)}

{long_html(s)}

<div class="section-h">Install</div>
{install_block}

{X.skillmd_html(s)}

{safety_html}

<div class="section-h">Tags</div>
<div class="tag-cloud">
{''.join(tag_link(t, all_skills) for t in (s.get('tags') or []))}
</div>

{faq}

{X.badge_box(s, SITE_URL)}

<div class="related">
<h2>Related skills</h2>
<div class="grid">{related_html}</div>
</div>
</main>

<aside class="sidebar">
<div class="row"><span>Author</span><span><a href="{esc(s.get('author_url', '#'))}">{esc(s['author'])}</a></span></div>
<div class="row"><span>Category</span><span>{esc(s.get('category', 'other'))}</span></div>
<div class="row"><span>Difficulty</span><span>{esc(s.get('difficulty', 'beginner'))}</span></div>
<div class="row"><span>Price</span><span>{esc(s.get('price', 'free'))}</span></div>
<div class="row"><span>Stars</span><span>{format(s.get('stars') or 0, ',')}</span></div>
<div class="row"><span>Updated</span><span>{esc(s.get('updated_at', ''))}</span></div>
{X.sidebar_rows(s)}
<a class="cta" href="{esc(s.get('repo_url', '#'))}" rel="noopener">View on GitHub →</a>
<p style="margin-top:8px;font-size:12px;color:var(--muted)"><a href="{esc(s.get('repo_url', '#'))}" rel="noopener">Inspect directory &amp; files</a> before installing.</p>
{"<p style=\"margin-top:6px;font-size:12px;color:var(--muted)\">Contains scripts &mdash; review code on GitHub before running the install command.</p>" if (s.get("meta") or {}).get("has_scripts") else ""}
{sidebar_promo(s)}
</aside>
</div>
</div>"""
    return layout(
        title=skill_title(s),
        description=f"{s.get('short_description', '').rstrip('.')}. By {s.get('author') or 'its author'} on GitHub, {fmt_stars(s.get('stars'))} stars. Install command, FAQ and alternatives.",
        body=body,
        canonical=f"/skills/{s['slug']}/",
        extra_head=jsonld,
    )


def render_listing(title: str, description: str, skills: list[dict], canonical: str) -> str:
    cards = "\n".join(skill_card(s) for s in sorted(skills, key=lambda x: -(x.get("stars") or 0))) or "<p>No skills in this group yet.</p>"
    cat_nav = ""
    cat_sort_bar = ""
    cat_sort_js = ""
    cur_cat = ""
    if canonical.startswith("/category/"):
        cur_cat = canonical.strip("/").split("/", 1)[-1]
        cat_nav = f'<div class="breadcrumb" style="margin-bottom:14px"><a href="/">Home</a> › <a href="/#categories">Categories</a> › <span>{esc(cur_cat.replace("-", " ").title())}</span></div>'
        cat_sort_bar = (
            '<div id="catSortBar" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:12px;font-size:13px;color:var(--muted)">'
            '<span>Sort:</span>'
            '<button type="button" data-catsort="stars" style="padding:3px 9px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:rgba(167,139,250,.2);color:inherit;cursor:pointer">Stars</button>'
            '<button type="button" data-catsort="commit" style="padding:3px 9px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:transparent;color:inherit;cursor:pointer">Last commit</button>'
            '<button type="button" id="catScriptsToggle" aria-pressed="false" style="margin-left:6px;padding:3px 9px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:transparent;color:inherit;cursor:pointer">Has scripts only</button>'
            '</div>'
        )
        rows_data = [
            {
                "slug": x["slug"],
                "name": x.get("name") or x["slug"],
                "short_description": x.get("short_description") or "",
                "category": x.get("category") or "other",
                "stars": x.get("stars") or 0,
                "author": x.get("author") or "",
                "featured": bool(x.get("featured")),
                "install": install_cmd(x),
                "repo_url": x.get("repo_url") or "",
                "has_scripts": bool((x.get("meta") or {}).get("has_scripts")),
                "commit_date": str((x.get("meta") or {}).get("pushed_at") or x.get("updated_at") or ""),
            }
            for x in sorted(skills, key=lambda y: -(y.get("stars") or 0))
        ]
        safe_json = json.dumps(rows_data, ensure_ascii=False).replace("<", "\u003c")
        cat_sort_js = (
            '<script id="catSortData" type="application/json">' + safe_json + '</script>'
            '<script>(function(){'
            'var bar=document.getElementById("catSortBar"),grid=document.querySelector("section .grid"),el=document.getElementById("catSortData");'
            'if(!bar||!grid||!el)return;'
            'var items=JSON.parse(el.textContent||"[]");'
            'var q=String.fromCharCode(34);'
            'var curMode="stars",onlyScripts=false;'
            'var tgl=document.getElementById("catScriptsToggle");'
            'var btnSt="font-size:12px;padding:4px 10px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:transparent;color:inherit;cursor:pointer";'
            'function e(v){return String(v||"").split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;").split(q).join("&quot;");}'
            'function f(n){n=n||0;return n>=1000?(Math.round(n/100)/10)+"k":String(n);}'
            'function render(){'
            'if(arguments.length&&typeof arguments[0]==="string")curMode=arguments[0];'
            'var arr=items.filter(function(s){return !onlyScripts||!!s.has_scripts;});'
            'if(curMode==="commit"){arr.sort(function(a,b){var da=a.commit_date||"",db=b.commit_date||"";if(da===db)return (b.stars||0)-(a.stars||0);if(!da)return 1;if(!db)return -1;return db.localeCompare(da);});}'
            'else{arr.sort(function(a,b){return (b.stars||0)-(a.stars||0);});}'
            'grid.innerHTML=arr.map(function(s){'
            'var feat=s.featured?"<span class="+q+"chip featured"+q+">&#9733; Featured</span>":"";'
            'var scr=s.has_scripts?"<span class="+q+"chip"+q+">has scripts</span>":"";'
            'var d=(curMode==="commit"&&s.commit_date)?"<span>"+e(s.commit_date.slice(0,10))+"</span>":"";'
            'var gh=s.repo_url?"<a href="+q+e(s.repo_url)+q+" rel="+q+"noopener"+q+" style="+q+"margin-left:8px;font-size:12px;opacity:.85"+q+">GitHub &rarr;</a>":"";'
            'return "<article class="+q+"card"+q+"><h3><a href="+q+"/skills/"+e(s.slug)+"/"+q+">"+e(s.name)+"</a></h3><p>"+e(s.short_description)+"</p><div class="+q+"meta"+q+"><span class="+q+"chip"+q+">"+e(s.category)+"</span><span>"+f(s.stars)+" &#9733;</span><span>by "+e(s.author)+"</span>"+feat+scr+d+"</div><div style="+q+"margin-top:10px;display:flex;align-items:center;flex-wrap:wrap;gap:4px"+q+"><button type="+q+"button"+q+" data-cmd="+q+e(s.install)+q+" style="+q+btnSt+q+">Copy install command</button>"+gh+"</div></article>";'
            '}).join("");'
            'bar.querySelectorAll("button[data-catsort]").forEach(function(b){b.style.background=b.getAttribute("data-catsort")===curMode?"rgba(167,139,250,.2)":"transparent";});'
            'if(tgl){tgl.setAttribute("aria-pressed",onlyScripts?"true":"false");tgl.style.background=onlyScripts?"rgba(167,139,250,.2)":"transparent";}'
            '}'
            'bar.addEventListener("click",function(ev){var b=ev.target.closest&&ev.target.closest("button[data-catsort]");if(b){render(b.getAttribute("data-catsort"));return;}var t=ev.target.closest&&ev.target.closest("#catScriptsToggle");if(t){onlyScripts=!onlyScripts;render();}});'
            '})();</script>'
        )
    body = f"""<div class="wrap">
<section class="hero" style="padding:50px 0 30px">
{cat_nav}
<h1>{esc(title)}</h1>
<p>{esc(description)}</p>
{cat_sort_bar}
</section>
<section>
<div class="grid">{cards}</div>
{make_affiliate_box("category") if cur_cat in ("automation", "integrations") else ""}
</section>
{cat_sort_js}
</div>"""
    ranked = sorted(skills, key=lambda x: -(x.get("stars") or 0))[:50]
    item_list = {
        "@context": "https://schema.org", "@type": "ItemList", "name": title,
        "numberOfItems": len(skills),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{SITE_URL}/skills/{x['slug']}/", "name": x.get("name") or x["slug"]}
            for i, x in enumerate(ranked)
        ],
    }
    extra = '<script type="application/ld+json">' + json.dumps(item_list, ensure_ascii=False).replace("</", "<\\/") + "</script>"
    return layout(title=f"{title} — {SITE_NAME}", description=description, body=body, canonical=canonical, extra_head=extra)


def render_compare(a: dict, b: dict) -> str:
    """Side-by-side comparison built only from real data: shared and unique tags, stars,
    last update, license, trigger count and install commands. No invented claims, so each
    page carries content specific to the pair."""
    na, nb = a["name"], b["name"]
    ta = {t.lower() for t in (a.get("tags") or [])} - GENERIC_TAGS
    tb = {t.lower() for t in (b.get("tags") or [])} - GENERIC_TAGS
    shared = sorted(ta & tb)
    only_a = sorted(ta - tb)[:6]
    only_b = sorted(tb - ta)[:6]
    sa, sb = a.get("stars") or 0, b.get("stars") or 0
    ma, mb = a.get("meta") or {}, b.get("meta") or {}
    ua = (ma.get("pushed_at") or a.get("updated_at") or "")[:10]
    ub = (mb.get("pushed_at") or b.get("updated_at") or "")[:10]
    tra, trb = a.get("triggers") or [], b.get("triggers") or []
    ca, cb = install_cmd(a), install_cmd(b)

    def chips(tags):
        return " ".join("<code>" + esc(t) + "</code>" for t in tags) or "—"

    def link(s):
        return '<a href="/skills/' + esc(s["slug"]) + '/">' + esc(s["name"]) + "</a>"

    def author(s):
        return ('<a href="' + esc(s.get("author_url") or "#") + '" rel="noopener">'
                + esc(s.get("author") or "") + "</a>")

    rows = [
        ("Category", esc(a.get("category", "other")), esc(b.get("category", "other"))),
        ("Author", author(a), author(b)),
        ("GitHub stars", fmt_stars(sa), fmt_stars(sb)),
        ("Last updated", esc(ua) or "—", esc(ub) or "—"),
        ("License", esc(ma.get("license") or "—"), esc(mb.get("license") or "—")),
        ("Difficulty", esc(a.get("difficulty", "beginner")), esc(b.get("difficulty", "beginner"))),
        ("Price", esc(a.get("price", "free")), esc(b.get("price", "free"))),
        ("Trigger phrases", str(len(tra)), str(len(trb))),
        ("Unique focus", chips(only_a), chips(only_b)),
    ]
    table = "".join("<tr><th>" + r[0] + "</th><td>" + r[1] + "</td><td>" + r[2] + "</td></tr>" for r in rows)

    verdict = []
    if shared:
        verdict.append("Both skills cover " + ", ".join(esc(t) for t in shared[:5]) + ".")
    if only_a:
        verdict.append("Pick " + link(a) + " if you need " + ", ".join(esc(t) for t in only_a[:3]) + ".")
    if only_b:
        verdict.append("Pick " + link(b) + " if you need " + ", ".join(esc(t) for t in only_b[:3]) + ".")
    if sa and sb and max(sa, sb) >= 1.5 * min(sa, sb):
        top = a if sa > sb else b
        verdict.append(link(top) + " is the more widely used repo (" + fmt_stars(max(sa, sb))
                       + " vs " + fmt_stars(min(sa, sb)) + " GitHub stars).")
    if ua and ub and ua != ub:
        newer = a if ua > ub else b
        verdict.append(link(newer) + " was updated more recently (" + esc(max(ua, ub)) + ").")
    verdict_html = "".join("<li>" + v + "</li>" for v in verdict)

    mem = _BEST_MEMBERSHIP or {}
    in_a = {t for t, _ in mem.get(a["slug"], [])}
    shared_guides = ['<a href="/best/' + t + '/">Best Claude Code skills for ' + esc(label) + "</a>"
                     for t, label in mem.get(b["slug"], []) if t in in_a]
    guides_html = ("<p>Both appear in: " + " · ".join(shared_guides) + "</p>") if shared_guides else ""

    diff = (na + " focuses on " + (", ".join(only_a[:3]) or "its own feature set") + "; "
            + nb + " focuses on " + (", ".join(only_b[:3]) or "its own feature set") + ".")
    if shared:
        diff += " Both cover " + ", ".join(shared[:3]) + "."
    qa = [
        ("What is the difference between " + na + " and " + nb + "?", diff),
        ("Can I install both " + na + " and " + nb + "?",
         "Yes. Each skill lives in its own folder under ~/.claude/skills/ (or .claude/skills/ inside a "
         "project), and Claude Code loads whichever one matches your request based on its description."),
        ("Which is more popular, " + na + " or " + nb + "?",
         (na if sa >= sb else nb) + " has more GitHub stars (" + fmt_stars(max(sa, sb))
         + " vs " + fmt_stars(min(sa, sb)) + ")."),
    ]
    faq_html = "".join("<h3>" + esc(q) + "</h3><p>" + esc(ans) + "</p>" for q, ans in qa)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}}
        for q, ans in qa]}
    crumb_ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL + "/"},
        {"@type": "ListItem", "position": 2, "name": na, "item": SITE_URL + "/skills/" + a["slug"] + "/"},
        {"@type": "ListItem", "position": 3, "name": na + " vs " + nb},
    ]}
    extra_head = ('<script type="application/ld+json">' + json.dumps(faq_ld, ensure_ascii=False) + "</script>"
                  + '<script type="application/ld+json">' + json.dumps(crumb_ld, ensure_ascii=False) + "</script>")

    overlap = esc(", ".join(shared[:3])) or "similar tasks"
    body = (
        '<div class="wrap cmp">'
        + '<div class="breadcrumb"><a href="/">Home</a> › ' + link(a) + " › vs " + esc(nb) + "</div>"
        + "<h1>" + esc(na) + " vs " + esc(nb) + "</h1>"
        + '<p class="short">Two Claude Code skills that overlap on ' + overlap
        + ". Here is how they differ, using data from their GitHub repos.</p>"
        + '<div class="section-h">Quick verdict</div><ul class="cmp-verdict">' + verdict_html + "</ul>"
        + '<div class="section-h">Side by side</div><div class="cmp-scroll"><table class="cmp-table">'
        + "<tr><th></th><th>" + link(a) + "</th><th>" + link(b) + "</th></tr>" + table + "</table></div>"
        + '<div class="section-h">What each one does</div>'
        + "<h2>" + esc(na) + "</h2><p>" + esc(a.get("short_description", "")) + "</p>"
        + "<h2>" + esc(nb) + "</h2><p>" + esc(b.get("short_description", "")) + "</p>"
        + '<div class="section-h">Install</div>'
        + "<p>" + link(a) + ":</p><pre><code>" + esc(ca) + "</code></pre>"
        + "<p>" + link(b) + ":</p><pre><code>" + esc(cb) + "</code></pre>"
        + guides_html
        + '<div class="section-h">FAQ</div>' + faq_html
        + "</div>",
    )
    return layout(
        title=na + " vs " + nb + ": Claude Code Skills Compared — " + SITE_NAME,
        description=(na + " vs " + nb + " for Claude Code: what they share, key differences, "
                     "GitHub stars, last update and install commands for both."),
        body=body,
        canonical="/compare/" + a["slug"] + "-vs-" + b["slug"] + "/",
        
                    noindex=True,
    )

def render_submit() -> str:
    body = """<div class="wrap">
<section class="hero">
<h1>Submit a skill</h1>
<p>Built a Claude Code skill? Open a PR or an issue on our GitHub repo. Include: name, GitHub URL, short description, category, tags.</p>
</section>
<section class="detail" style="display:block;padding-top:0">
<h2>Before and after you submit</h2>
<p><strong>Check it first.</strong> <a href="/skills/skill-doctor/">skill-doctor</a> finds the silent problems that stop a skill from loading or triggering (file name, YAML, description), or paste your SKILL.md into the <a href="/tools/skill-md-validator/">SKILL.md Validator</a>.</p>
<p><strong>Then tell people.</strong> <a href="/skills/humblebrag/">humblebrag</a> turns your skill into launch posts for Reddit, Show HN, Product Hunt and X that follow each community's rules, plus a posting schedule and replies to comments.</p>
</section>
</div>"""
    return layout(
        title=f"Submit a skill — {SITE_NAME}",
        description="Submit your Claude Code skill, plugin, or agent to the directory.",
        body=body,
        canonical="/submit/",
    )


def write_file(rel: str, content: str) -> None:
    p = OUT / rel.lstrip("/")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")


def write_sitemap(urls: list[str], lastmods: dict | None = None) -> None:
    """Write grouped sitemap-<type>.xml files plus a sitemap.xml index.

    Only entries with a real lastmod get a <lastmod> tag; omitting it is better
    SEO than stamping every URL with today's date, which Google ignores or distrusts.
    """
    lastmods = lastmods or {}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    buckets = {
        "skills":     [u for u in urls if u.startswith("/skills/")],
        "categories": [u for u in urls if u.startswith("/category/")],
        "tags":       [u for u in urls if u.startswith("/tag/")],
        "compare":    [u for u in urls if u.startswith("/compare/")],
        "best":       [u for u in urls if u.startswith("/best/")],
        "blog":       [u for u in urls if u.startswith("/blog/")],
        "tools":      [u for u in urls if u.startswith("/tools/")],
    }
    taken = {u for group in buckets.values() for u in group}
    buckets["pages"] = [u for u in urls if u not in taken]

    def _entry(u: str) -> str:
        lm = lastmods.get(u)
        if lm:
            return f"<url><loc>{SITE_URL}{u}</loc><lastmod>{lm}</lastmod></url>"
        return f"<url><loc>{SITE_URL}{u}</loc></url>"

    written: list[tuple[str, str]] = []
    for name, group in buckets.items():
        if not group:
            continue
        items = "\n".join(_entry(u) for u in group)
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{items}\n</urlset>"
        )
        fname = f"sitemap-{name}.xml"
        write_file(fname, xml)
        group_lms = [lastmods.get(u) for u in group if lastmods.get(u)]
        written.append((fname, max(group_lms) if group_lms else now))

    idx_items = "\n".join(
        f"<sitemap><loc>{SITE_URL}/{f}</loc><lastmod>{lm}</lastmod></sitemap>"
        for f, lm in written
    )
    idx_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{idx_items}\n</sitemapindex>"
    )
    write_file("sitemap.xml", idx_xml)

def write_robots() -> None:
    txt = f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"
    write_file("robots.txt", txt)


def write_rss(skills: list[dict]) -> None:
    now = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    items = []
    for s in skills[:50]:
        items.append(f"""<item>
<title>{esc(s['name'])}</title>
<link>{SITE_URL}/skills/{esc(s['slug'])}/</link>
<guid>{SITE_URL}/skills/{esc(s['slug'])}/</guid>
<description>{esc(s.get('short_description', ''))}</description>
</item>""")
    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
<title>{SITE_NAME}</title>
<link>{SITE_URL}</link>
<description>{SITE_TAGLINE}</description>
<lastBuildDate>{now}</lastBuildDate>
{''.join(items)}
</channel>
</rss>"""
    write_file("rss.xml", rss)


CF_HEADERS = """# Cloudflare Pages custom headers
/*
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: geolocation=(), microphone=(), camera=()
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
Cache-Control: public, max-age=0, s-maxage=86400, stale-while-revalidate=604800
CDN-Cache-Control: public, max-age=86400, stale-while-revalidate=604800

/*.xml
Cache-Control: public, max-age=3600, s-maxage=86400
CDN-Cache-Control: public, max-age=86400

/data/*
Cache-Control: public, max-age=3600
CDN-Cache-Control: public, max-age=3600
Access-Control-Allow-Origin: *
"""

ADSENSE_CLIENT = "ca-pub-1165575823628186"
ADS_TXT = "google.com, pub-1165575823628186, DIRECT, f08c47fec0942fa0\n"

PRIVACY_HTML = """<div class="wrap"><div class="detail" style="display:block;max-width:760px">
<h1>Privacy policy</h1>
<p class="short">Last updated: December 3, 2026</p>
<article class="long">
<p>SkillNest (skillnest.dev) is a free directory of open-source Claude Code skills. This page explains what data is collected when you visit the site and how it is used.</p>
<h2>What we collect</h2>
<ul>
<li><strong>No accounts.</strong> SkillNest has no sign-up or login, and we don't ask for your name, email or other personal details to browse the site.</li>
<li><strong>Analytics.</strong> We use Google Analytics (via Google Tag Manager) and Cloudflare Web Analytics to count visits and see which pages are useful. These tools record things like the pages you view, your approximate location (country/city), browser and device type, and how you arrived at the site. Cloudflare Web Analytics does not use cookies.</li>
<li><strong>Server logs.</strong> Our host, Cloudflare, processes IP addresses and request data to serve the site and protect it from abuse.</li>
<li><strong>What you send us.</strong> If you submit a skill or report an issue, that happens on GitHub and is public there, under GitHub's own privacy policy. If you contact us, we use your details only to reply.</li>
</ul>
<h2>Advertising and cookies</h2>
<p>SkillNest shows ads served by Google AdSense. Third-party vendors, including Google, use cookies to serve ads based on your prior visits to this website or other websites. Google's use of advertising cookies enables it and its partners to serve ads to you based on your visits to this and/or other sites on the Internet.</p>
<p>You can opt out of personalized advertising by visiting <a href="https://adssettings.google.com/" rel="noopener">Google Ads Settings</a>, or opt out of some third-party vendors' use of cookies for personalized advertising at <a href="https://www.aboutads.info/choices/" rel="noopener">aboutads.info</a>. To learn more, see <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">how Google uses information from sites that use its services</a>.</p>
<p>Visitors in the European Economic Area, the UK and Switzerland are asked for consent before personalized ads or non-essential cookies are used, through a consent message provided by Google.</p>
<p>Some links on SkillNest are affiliate links, tracked by our affiliate partner (Impact). If you buy through one, we may earn a commission at no extra cost to you. Affiliate tracking may set its own cookies.</p>
<h2>How we use the data</h2>
<p>To run and improve the site, understand which content helps people, keep the site secure, and show ads that pay for hosting and development. We don't sell personal data.</p>
<h2>Your choices</h2>
<ul>
<li>Block or delete cookies in your browser settings. The site works without them.</li>
<li>Use the opt-out links above for personalized ads.</li>
<li>Use a browser extension or setting that blocks analytics.</li>
</ul>
<h2>Children</h2>
<p>SkillNest is a site for software developers and is not directed at children under 13.</p>
<h2>Changes</h2>
<p>If this policy changes, we'll update this page and the date at the top.</p>
<h2>Contact</h2>
<p>Questions about privacy: open an issue on <a href="https://github.com/skillnest-dev/claude-skills-dir/issues" rel="noopener">GitHub</a>.</p>
</article></div></div>"""

ABOUT_HTML = """<div class="wrap"><div class="detail" style="display:block;max-width:760px">
<h1>About SkillNest</h1>
<p class="short">A free, independent directory of open-source skills for Claude Code and other AI coding agents.</p>
<article class="long">
<h2>What SkillNest does</h2>
<p>Claude skills are scattered across thousands of GitHub repositories. SkillNest collects them in one place, sorts them into categories and use-case guides, and shows for each skill what it does, when Claude uses it, how to install it, and whether its files contain anything you should check first.</p>
<ul>
<li><strong>Every skill page</strong> has copy-paste install commands for Claude Code, Codex and the skills CLI, plus a link to the source.</li>
<li><strong>An automated <a href="/safety/">safety scan</a></strong> reads each skill's files every week and flags things like remote scripts piped into a shell, auto-running hooks and credential access.</li>
<li><strong><a href="/best/">Best-of guides</a></strong> pick the strongest skills for a task, from SEO to slide decks.</li>
<li><strong>Free tools</strong> such as the <a href="/tools/skill-md-validator/">SKILL.md validator</a> help authors ship skills that load and trigger.</li>
</ul>
<h2>How skills get listed</h2>
<p>Skills are found by scanning public GitHub repositories, and authors can <a href="/submit/">submit their own</a>. Listings are free. Rankings use relevance and GitHub stars; nobody can pay to change a skill's safety result.</p>
<h2>Independence</h2>
<p>SkillNest is a community project. It is not affiliated with, endorsed by or sponsored by Anthropic. "Claude" and "Claude Code" are trademarks of Anthropic. Skills listed here are made by their own authors and licensed under their own terms.</p>
<h2>How the site is funded</h2>
<p>SkillNest is free to use. It is supported by ads and some affiliate links; see the <a href="/privacy/">privacy policy</a> for details.</p>
<h2>Contact</h2>
<p>Found a wrong listing, a broken link or a bad safety result? Open an issue on <a href="https://github.com/skillnest-dev/claude-skills-dir/issues" rel="noopener">GitHub</a>. Skill authors can ask to update or remove their listing the same way.</p>
</article></div></div>"""

CF_REDIRECTS = """# Cloudflare Pages redirects
/*    /404.html    404
"""

NOT_FOUND = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>404 — """ + SITE_NAME + """</title><meta name="robots" content="noindex">
<style>body{font:16px/1.5 ui-sans-serif,system-ui,sans-serif;background:#0a0a0f;color:#e8eaed;min-height:100vh;display:flex;align-items:center;justify-content:center;margin:0;text-align:center;padding:20px}.b{max-width:420px}h1{font-size:56px;color:#a78bfa;margin:0 0 10px}h2{color:#fff;font-weight:600;margin:0 0 16px;font-size:20px}p{color:#9aa0a6;margin:0 0 24px}a{color:#a78bfa;text-decoration:none;font-weight:600;border:1px solid #a78bfa;padding:10px 20px;border-radius:8px;display:inline-block}a:hover{background:#a78bfa;color:#000}</style>
<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);})(window,document,'script','dataLayer','GTM-NV5B9DJX');</script>
</head><body><div class="b"><h1>404</h1><h2>Skill not found</h2>
<p>This skill may have been removed, renamed, or never existed.</p>
<a href="/">← Browse all skills</a></div></body></html>"""


# --- Data cleanup at build time (scraper output stays untouched) ---------------
import re as _re
import extras as X
import safety_page as SV
CSS += SV.CSS.replace('<style>', '').replace('</style>', '')
try:
    from troubleshoot_posts import TROUBLESHOOT_POSTS
except ImportError:
    TROUBLESHOOT_POSTS = []

FAKE_SEEDS = {"claude-api", "code-review", "dataviz", "deep-research", "docs",
              "google-workspace", "loop", "plugin-authoring", "schedule"}
LEAKED = {"claude-code", "free-claude-code", "system-prompts-leaks"}
# Curated lists, tutorials and templates: useful repos, but not installable skills.
NON_SKILL_RX = _re.compile(
    r"github\.com/[^/]+/awesome[-_]|github\.com/f/prompts\.chat|github\.com/shareAI-lab/learn-claude-code"
    r"|github\.com/anthropics/skills/tree/main/(spec|template)/?$"
    r"|github\.com/[^/]+/https?-github|github\.com/[^/]+/gh-repo-clone-",  # copies named after another repo URL
    _re.I,
)
SEED_URLS = {s: f"https://github.com/skillnest-dev/claude-skills-dir/tree/main/skills/{s}"
             for s in ("docx", "pdf", "pptx", "xlsx", "skill-creator")}
SEED_URLS["security-review"] = "https://github.com/anthropics/claude-code-security-review"
SKILL_RX = _re.compile(r"claude|skill|\bmcp\b|anthropic|codex|agent", _re.I)
CATEGORY_OVERRIDES = {slug: cat for cat, slugs in {
    "game-dev": ["godogen", "godotmaker"],
    "design": ["oil-ui", "motion-dev-animations-skill"],
    "content-creation": ["narrator-ai-cli-skill", "nano-banana-pro-prompts-recommend-skill", "banana-claude",
                         "video-fetcher-to-markdown", "claude-shorts", "humanizer-skill", "html-explainer",
                         "claude-repurpose", "khan-explainer"],
    "business": ["court-skill", "hiring-panel-skill", "hormozi-skills", "on-page-seo",
                 "product-manager-skills", "orangeo-ai-visibility-skill"],
    "meta": ["one-skill-to-rule-them-all", "soul-md", "skillcompass", "attention-control"],
    "development": ["pinme", "chisle", "antivibe", "claude-skill-web-clone", "abide", "ai-agent-team",
                    "claude-code-rails-upgrade-skill", "building-with-typesafe-jev", "dex"],
    "research": ["answer-me-with-html", "llm-council-skill", "grazer-skill"],
    "document-processing": ["ai-doc-gen"],
    "reference": ["claude-code-for-beginners"],
    "integrations": ["application-skills", "vast-cli", "aelf-skills"],
    "automation": ["job-application-agent"],
    "lifestyle": ["qingsheng-skill"],
}.items() for slug in slugs}
# Hand-checked fixes for high-star skills the automatic guess got wrong
CATEGORY_OVERRIDES.update({
    "ecc": "meta", "hermes-agent": "meta", "agency-agents": "meta", "gstack": "meta", "paperclip": "meta",
    "firecrawl": "automation", "scrapling": "automation", "agent-reach": "automation",
    "graphify": "development", "impeccable": "design", "hyperframes": "content-creation", "ruview": "other",
})
CATEGORY_RULES = [(c, _re.compile(p)) for c, p in [
    ("game-dev", r"\bgodot|\bgames?\b(?!-chang)|game.?dev|\bunity\b|\bbevy\b|\bunreal\b"),
    ("security", r"security|pentest|vulnerab|audit|\bctf\b"),
    ("design", r"\bui\b|ui-ux|design|figma|tailwind|animation|frontend"),
    ("content-creation", r"video|image|tts|youtube|tiktok|podcast|writing|content|copywrit|humaniz"),
    ("business", r"\bseo\b|marketing|sales|business|\bads\b|resume|\bjob|career|product-manager|startup"),
    ("research", r"research|paper|arxiv|literature|scholar"),
    ("document-processing", r"\bpdf\b|docx|markdown|document|obsidian|notes|excel|pptx"),
    ("charts", r"chart|analytics|\bsql\b|visualiz|dashboard|\bdata\b"),
    ("automation", r"automat|workflow|cron|browser|scrap|crawl"),
    ("integrations", r"\bmcp\b|integration|slack|notion|api\b|telegram|discord"),
    ("meta", r"skill-manag|prompt|memory|context|meta-skill|skills? (hub|collection|library)|awesome"),
    ("development", r"code|coding|dev|refactor|test|git|programming|framework|react|python|rust|typescript"),
]]


def clean_skills(raw: list[dict]) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for s in raw:
        slug = s.get("slug", "")
        if slug in FAKE_SEEDS or slug in LEAKED:
            continue
        if NON_SKILL_RX.search(s.get("repo_url") or ""):
            continue  # curated list / tutorial / template, not a skill
        text = " ".join([s.get("name") or "", slug, s.get("short_description") or "",
                         " ".join(s.get("tags") or [])]).lower()
        if slug in SEED_URLS:
            s["repo_url"] = s["author_url"] = SEED_URLS[slug]
        elif not SKILL_RX.search(text):
            continue  # not a Claude skill (generic awesome-lists etc.)
        tidy_skill(s)
        if slug in CATEGORY_OVERRIDES:
            s["category"] = CATEGORY_OVERRIDES[slug]
        elif s.get("category", "other") == "other":
            for cat, rx in CATEGORY_RULES:
                if rx.search(text):
                    s["category"] = cat
                    break
        if not s.get("short_description"):
            s["short_description"] = f"{s.get('name', slug)} — a Claude Code skill by {s.get('author', 'unknown')}."
        if slug in ("skills", "claude-skills"):
            m = _re.search(r"github\.com/([^/]+)/([^/#?]+)", s.get("repo_url") or "")
            if m:
                s["slug"] = f"{m.group(1)}-{m.group(2)}".lower()
        if s["slug"] in seen:
            continue
        seen.add(s["slug"])
        s["featured"] = False
        out.append(s)
    claude_tagged = [x for x in out if any("claude" in t for t in (x.get("tags") or []))]
    for s in sorted(claude_tagged, key=lambda x: -(x.get("stars") or 0))[:6]:
        s["featured"] = True
    return out


# --- SEO helpers ---------------------------------------------------------------


def install_cmd(s: dict) -> str:
    slug = s["slug"]
    repo = (s.get("repo_url") or "").rstrip("/")
    base, _, sub = repo.partition("/tree/")
    if sub and "/" in sub:
        path = sub.split("/", 1)[1]
        return (f"git clone --depth 1 {base}.git /tmp/{slug}-src\n"
                f"cp -r /tmp/{slug}-src/{path} ~/.claude/skills/{slug}")
    coll = (s.get("meta") or {}).get("skill_md_path", "")
    if coll and "/" in coll:
        parent = coll.rsplit("/", 1)[0]
        return (f"git clone --depth 1 {repo}.git /tmp/{slug}-src\n"
                f"cp -r /tmp/{slug}-src/{parent}/* ~/.claude/skills/")
    return f"git clone --depth 1 {repo}.git ~/.claude/skills/{slug}"


def faq_block(s: dict, cmd: str) -> tuple[str, str]:
    name, author = s["name"], s.get("author", "its author")
    cat = s.get("category", "other")
    desc = s.get("long_description") or s.get("short_description") or ""
    stars = s.get("stars") or 0
    qa = [
        (f"What is {name}?", desc or f"{name} is a Claude Code skill by {author}."),
        (f"How do I install {name} in Claude Code?",
         f"Clone it into your personal skills folder: {cmd.replace(chr(10), ' && ')} — Claude Code picks it up automatically."),
        (f"How do I install {name} globally in Claude Code?",
         f"Drop the skill folder into ~/.claude/skills/{s['slug']}/ instead of a project-local .claude/skills/. Globally installed skills are available in every Claude Code session, on any project, without needing to copy the skill into each repo. To check it loaded, type / in Claude Code: the skill appears in the slash-command menu under its folder name."),
        (f"Is {name} free?",
         f"{name} is open source on GitHub ({stars:,} stars at last check) and published by {author}."),
        (f"What are alternatives to {name}?",
         f"Browse other {cat.replace('-', ' ')} skills in the {cat.replace('-', ' ').title()} category of this directory."),
    ]
    items = "".join(f"<h3 style=\"font-size:16px;color:#fff;margin:18px 0 6px\">{esc(q)}</h3><p>{esc(a)}</p>" for q, a in qa)
    html_block = f'<div class="section-h">FAQ</div>\n<div class="faq">{items}</div>'
    data = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}
    return html_block, f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


GENERIC_TAGS = {
    "claude-code", "claude-skills", "agent-skills", "claude", "codex", "ai", "skills", "skill",
    "claude-skill", "agent-skill", "ai-agents", "agents", "llm", "anthropic", "cursor", "gemini-cli",
    "mcp", "claude-ai", "ai-tools", "automation", "productivity", "developer-tools", "agentic-ai",
    "openai", "claude-code-skills", "claude-code-skill", "gemini", "copilot", "opencode", "windsurf",
    "vibe-coding", "ai-agent", "agent", "prompt-engineering",
}


def compare_pairs(skills: list[dict], per_skill: int = 3, limit: int = 60,
                  min_shared: int = 2, min_stars: int = 50) -> list[tuple[dict, dict]]:
    """Pair skills that are real alternatives to each other.

    Two skills are paired only when they share at least `min_shared` specific tags
    (generic tags such as "claude-code" do not count). More overlap and more combined
    stars rank first, and each skill appears in at most `per_skill` pairs so a few
    popular skills do not dominate. Unrelated top-of-category pairs (the old
    behaviour) produced thin pages nobody searches for, so they are no longer built.
    """
    def spec(s: dict) -> set[str]:
        return {t.lower() for t in (s.get("tags") or [])} - GENERIC_TAGS

    pool = [s for s in skills
            if s.get("category", "other") != "other" and (s.get("stars") or 0) >= min_stars]
    tagsets = [spec(s) for s in pool]
    cands = []
    for i in range(len(pool)):
        for j in range(i + 1, len(pool)):
            shared = len(tagsets[i] & tagsets[j])
            if shared >= min_shared:
                stars = (pool[i].get("stars") or 0) + (pool[j].get("stars") or 0)
                cands.append((shared, stars, i, j))
    cands.sort(key=lambda c: (-c[0], -c[1]))

    used: dict[str, int] = {}
    pairs: list[tuple[dict, dict]] = []
    for _, _, i, j in cands:
        a, b = pool[i], pool[j]
        if used.get(a["slug"], 0) >= per_skill or used.get(b["slug"], 0) >= per_skill:
            continue
        pairs.append((a, b))
        used[a["slug"]] = used.get(a["slug"], 0) + 1
        used[b["slug"]] = used.get(b["slug"], 0) + 1
        if len(pairs) >= limit:
            break
    return pairs


# --- SEO round 2 ---------------------------------------------------------------
CAT_TOPIC = {
    "automation": "automating workflows, browsers and recurring tasks",
    "business": "marketing, SEO, sales, hiring and product work",
    "charts": "data analysis, SQL, dashboards and visualization",
    "content-creation": "video, images, writing and social content",
    "design": "UI/UX, frontend design and animation",
    "development": "coding, refactoring, testing and shipping software",
    "document-processing": "PDF, Word, Excel, Markdown and notes",
    "game-dev": "building games with Godot, Unity, Bevy and the web",
    "integrations": "MCP servers, APIs and third-party apps",
    "lifestyle": "everyday life and personal use",
    "meta": "managing prompts, memory, context and other skills",
    "reference": "learning Claude Code and reference material",
    "research": "research, papers and multi-source synthesis",
    "security": "security audits, pentesting and code review",
}


def by_stars(items: list[dict]) -> list[dict]:
    return sorted(items, key=lambda x: -(x.get("stars") or 0))


def category_desc(cat: str, items: list[dict]) -> str:
    top = ", ".join(s["name"] for s in by_stars(items)[:3])
    topic = CAT_TOPIC.get(cat, cat.replace("-", " "))
    return (f"{len(items)} open-source Claude Code skills for {topic}, ranked by GitHub stars "
            f"with one-line install commands. Top picks: {top}.")


def breadcrumb_jsonld(s: dict) -> str:
    cat = s.get("category", "other")
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
        {"@type": "ListItem", "position": 2, "name": cat.replace("-", " ").title(), "item": f"{SITE_URL}/category/{cat}/"},
        {"@type": "ListItem", "position": 3, "name": s["name"], "item": f"{SITE_URL}/skills/{s['slug']}/"},
    ]}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def website_jsonld() -> str:
    data = {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": f"{SITE_URL}/",
            "potentialAction": {"@type": "SearchAction", "target": f"{SITE_URL}/?q={{search_term_string}}",
                                "query-input": "required name=search_term_string"}}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


SEARCH_HTML = """<div class="search"><input id="q" type="search" placeholder="Search skills by name, tag or use case…" aria-label="Search skills" autocomplete="off"><button type="button" id="qScripts" aria-pressed="false" style="padding:0 14px;border-radius:10px;border:1px solid var(--border);background:var(--card);color:var(--fg);font-size:13px;cursor:pointer;white-space:nowrap">Has scripts</button></div>
<div id="results" class="grid" style="margin-top:16px"></div>
<script>
(function(){
  var q=document.getElementById('q'),out=document.getElementById('results'),data=null;
  function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  function fmtStars(n){n=n||0;return n>=1000?(Math.round(n/100)/10)+'k':String(n);}
  function card(s){var scr=hasScr(s)?'<span class="chip">has scripts</span>':'';var gh=s.repo_url?'<a href="'+esc(s.repo_url)+'" rel="noopener" style="margin-left:8px;font-size:12px;opacity:.85">GitHub &rarr;</a>':'';return '<article class="card"><h3><a href="/skills/'+esc(s.slug)+'/">'+esc(s.name)+'</a></h3><p>'+esc(s.short_description)+'</p><div class="meta"><span class="chip">'+esc(s.category)+'</span><span>'+fmtStars(s.stars)+' \u2605</span><span>by '+esc(s.author)+'</span>'+scr+'</div><div style="margin-top:10px;display:flex;align-items:center;flex-wrap:wrap;gap:4px"><button type="button" data-cmd="'+esc(s.install||'')+'" style="font-size:12px;padding:4px 10px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:transparent;color:inherit;cursor:pointer">Copy install command</button>'+gh+'</div></article>';}
  var sortMode='stars';
  function commitDate(s){return String(s.pushed_at||s.updated_at||'');}
  function run(){
    var v=q.value.trim().toLowerCase();
    if(!v){out.innerHTML='';return;}
    var terms=v.split(/\\s+/);
    var hits=data.filter(function(s){var t=[s.name,s.slug,s.short_description,(s.tags||[]).join(' '),s.category].join(' ').toLowerCase();return terms.every(function(w){return t.indexOf(w)>-1;});});
    if(sortMode==='commit'){
      hits.sort(function(a,b){var da=commitDate(a),db=commitDate(b);if(da===db)return (b.stars||0)-(a.stars||0);if(!da)return 1;if(!db)return -1;return db.localeCompare(da);});
    }else{
      hits.sort(function(a,b){return (b.stars||0)-(a.stars||0);});
    }
    if(!hits.length){out.innerHTML='<p style="color:var(--muted)">No skills match \u201c'+esc(v)+'\u201d. Try a broader word, browse the <a href="/best/">best skills by topic</a>, or <a href="/submit/">suggest a skill</a>.</p>';return;}
    var bar='<div style="display:flex;gap:8px;align-items:center;margin-bottom:10px;font-size:13px;color:var(--muted)"><span>Sort:</span><button type="button" data-sort="stars" style="padding:3px 9px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:'+(sortMode==='stars'?'rgba(167,139,250,.2)':'transparent')+';color:inherit;cursor:pointer">Stars</button><button type="button" data-sort="commit" style="padding:3px 9px;border-radius:6px;border:1px solid rgba(127,127,127,.45);background:'+(sortMode==='commit'?'rgba(167,139,250,.2)':'transparent')+';color:inherit;cursor:pointer">Last commit</button></div>';
    var note=hits.length>24?'<p style="color:var(--muted)">Showing the top 24 of '+hits.length+' matches. Add another word to narrow it down.</p>':'';
    var items=hits.slice(0,24).map(function(s){var h=card(s);var d=commitDate(s).slice(0,10);return sortMode==='commit'&&d?h.replace('</div><button','<span>'+esc(d)+'</span></div><button'):h;}).join('');
    out.innerHTML=bar+note+items;
    out.querySelectorAll('button[data-sort]').forEach(function(btn){btn.addEventListener('click',function(){sortMode=btn.getAttribute('data-sort');run();});});
  }
  function load(cb){if(data)return cb();fetch('/data/skills.json').then(function(r){return r.json();}).then(function(d){data=d;cb();});}
  q.addEventListener('input',function(){load(run);});
  if(qs){qs.addEventListener('click',function(){onlyScripts=!onlyScripts;load(run);});}
  var p=new URLSearchParams(location.search).get('q');
  if(p){q.value=p;load(run);}
})();
</script>"""


# --- Round 3: best-of guides, llms.txt, IndexNow --------------------------------
INDEXNOW_KEY = "e33b9eaee844da66f9e785d5f65d9cbe"
BEST_TOPICS = [
    ("seo", "SEO", r"\bseo\b|search engine|serp|backlink|ai-visibility"),
    ("marketing", "Marketing", r"marketing|\bads\b|copywrit|growth|social media"),
    ("writing", "Writing", r"writing|blog|humaniz|copy|essay"),
    ("video", "Video", r"video|youtube|tiktok|remotion|shorts"),
    ("design", "UI Design", r"\bui\b|ui-ux|design|figma|tailwind|frontend"),
    ("python", "Python", r"python|pytest|django|fastapi"),
    ("react", "React & Next.js", r"\breact\b|nextjs|next\.js"),
    ("testing", "Testing", r"\btests?\b|testing|playwright|e2e|\bqa\b"),
    ("git", "Git & GitHub", r"\bgit\b|\bgit-|commit message|pull request|code review|changelog"),
    ("docker", "Docker & DevOps", r"docker|kubernetes|devops|ci/cd|deploy"),
    ("security", "Security", r"security|pentest|vulnerab|audit"),
    ("data", "Data Analysis", r"\bdata\b|analytics|\bsql\b|dashboard|chart"),
    ("research", "Research", r"research|paper|arxiv|literature"),
    ("documents", "PDF & Documents", r"\bpdf\b|docx|document|markdown"),
    ("obsidian", "Obsidian & Notes", r"obsidian|note-taking|\bnotes\b"),
    ("automation", "Automation", r"automat|workflow|browser|scrap|crawl"),
    ("mcp", "MCP", r"\bmcp\b"),
    ("game-dev", "Game Development", r"\bgodot|\bgames?\b(?!-chang)|game.?dev|\bunity\b|\bbevy\b|\bunreal\b|\bphaser\b|\broblox\b|\bsprites?\b"),
    ("humanizer", "Humanizing AI Text", r"humaniz|undetect|sound human|avoid.ai.writing"),
    # --- New discovery pages (added for SEO: high-intent "best X" queries) ---
    ("typescript", "TypeScript", r"typescript|\btsx?\b|\bts-"),
    ("rust", "Rust", r"\brust\b|\bcargo\b|\bcrate\b"),
    ("golang", "Go", r"\bgolang\b|\bgo-lang\b"),
    ("debugging", "Debugging", r"debug|troubleshoot|stack trace|error handling|fix.{1,10}bug"),
    ("refactoring", "Refactoring", r"refactor|clean.?up|rewrite|modernize|migrat"),
    ("api", "APIs & Backend", r"\bapi\b|\brest\b|graphql|endpoint|openapi|swagger"),
    ("database", "Databases", r"database|\bdb\b|\bsql\b|postgres|mysql|mongodb|redis|supabase|prisma"),
    ("beginners", "Beginners", r"beginner|getting.started|from.scratch|newbie|first.steps|for.beginners"),
    ("mobile", "Mobile (iOS & Android)", r"\bios\b|\bandroid\b|react.native|flutter|swift|kotlin|\bmobile\b"),
    ("ai-ml", "AI & Machine Learning", r"machine.learning|\bllm\b|\bembedding\b|\bvector\b|\brag\b|\bprompt\b"),
    # --- Added 2026-12-02 from Google autocomplete research ("claude skills for ...") ---
    ("web-design", "Web Design", r"web.?design|website (design|builder|clone|redesign)|landing.?page|scroll.?(craft|animation)|webpage"),
    ("presentations", "Presentations & Slides", r"slides?\b|presentation|pptx|\bdeck\b|powerpoint|keynote"),
    ("image-generation", "Image Generation", r"image (gen|generation|editing)|generate images?|nano.?banana|midjourney|stable.?diffusion|\bdall|text.to.image|gpt.?image"),
    ("finance", "Finance & Trading", r"financ|stock (market|analysis|screen|research|trading)|\bstocks? and|\betfs?\b|\btrading (desk|system|bot|strateg)|algo.?trad|\binvest(ing|ment|or)|accounting|crypto(currency| wallet| trading|-dev| dev| self)|bitcoin|\bdefi\b|\btax\b|bookkeep|portfolio (track|analys|management)"),
    ("resume", "Resumes & Job Search", r"resume|\bcv\b|job (search|hunt|application)|cover letter|career|hiring|recruit"),
    ("students", "Students & Studying", r"student|\bstudy|homework|flashcard|\bexams?\b|\btutor\b|lecture|course notes|thesis"),
    ("token-usage", "Reducing Token Usage", r"token (usage|cost|budget|saving|efficien)|save tokens|fewer tokens|reduce tokens|tokens? (usage|waste)|context window|context (rot|bloat)|caveman|usage limit|token.?hunter|context.?mode"),
]


def skill_text(s: dict) -> str:
    return " ".join([s.get("name") or "", s.get("slug") or "", s.get("short_description") or "",
                     " ".join(s.get("tags") or [])]).lower()


def _topic_tier(rx, s: dict) -> int:
    """2 = topic in the name, 1 = in the short description, 0 = only in tags, -1 = no match."""
    if rx.search(f"{s.get('name') or ''} {s.get('slug') or ''}".lower()):
        return 2
    if rx.search((s.get("short_description") or "").lower()):
        return 1
    if rx.search(" ".join(s.get("tags") or []).lower()):
        return 0
    return -1


def best_pages(skills: list[dict], min_items: int = 5, top: int = 20) -> list[tuple[str, str, list[dict]]]:
    out = []
    for slug, label, pattern in BEST_TOPICS:
        rx = _re.compile(pattern)
        scored = [(_topic_tier(rx, s), s) for s in skills if (s.get("safety") or {}).get("verdict") != "high"]
        strong = [(tier, s) for tier, s in scored if tier >= 1]
        pool = strong if len(strong) >= min_items else [(tier, s) for tier, s in scored if tier >= 0]
        if len(pool) >= min_items:
            pool.sort(key=lambda ts: (-ts[0], -(ts[1].get("stars") or 0)))
            out.append((slug, label, [s for _, s in pool][:top]))
    return out


def render_best(slug: str, label: str, items: list[dict]) -> str:
    year = datetime.now().year
    title = f"Best Claude Code Skills for {label} ({year})"
    desc = (f"The top {len(items)} open-source Claude Code skills for {label}, ranked by relevance, then GitHub stars, "
            f"with what each one does and a one-line install command.")
    rows = []
    for i, s in enumerate(items, 1):
        rows.append(
            f'<li style="margin:0 0 22px"><h3 style="font-size:19px;color:#fff;margin-bottom:4px">{i}. '
            f'<a href="/skills/{esc(s["slug"])}/">{esc(s["name"])}</a></h3>'
            f'<p style="color:var(--muted);margin-bottom:6px">{esc(s.get("short_description", ""))}</p>'
            f'<p style="font-size:13px;color:var(--muted)">{fmt_stars(s.get("stars"))} ★ · by {esc(s.get("author", ""))} · '
            f'<a href="/category/{esc(s.get("category", "other"))}/">{esc(s.get("category", "other"))}</a></p>'
            f'<pre style="margin-top:8px"><code>{esc(install_cmd(s))}</code></pre></li>')
    others = " ".join(f'<a href="/best/{b}/">{esc(lb)}</a>' for b, lb, _ in best_pages_cache if b != slug)
    body = f"""<div class="wrap">
<div class="breadcrumb" style="margin-top:24px"><a href="/">Home</a> › <a href="/best/">Best skills</a> › {esc(label)}</div>
<section class="hero" style="padding:30px 0 20px">
<h1>{esc(title)}</h1>
<p>{esc(desc)} Skills use the open SKILL.md format, so most also work in Codex CLI and other agents that support it.</p>
</section>
{best_guide_html(slug, label, items)}
{seo_promo_full('best-' + slug) if slug in SEO_PROMO_TOPICS else ''}
<section class="detail" style="display:block;padding-top:0">
<ol style="list-style:none;padding:0">{''.join(rows)}</ol>
<p style="color:var(--muted);font-size:14px">Skills that name the topic come first, then skills that describe it; ties are ranked by GitHub stars at the last update. Always review a skill's code before installing it.</p>
</section>
<section><h2>More guides</h2><div class="tag-cloud">{others}</div></section>
</div>"""
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": title, "itemListElement": [
        {"@type": "ListItem", "position": i, "url": f"{SITE_URL}/skills/{s['slug']}/", "name": s["name"]}
        for i, s in enumerate(items, 1)]}
    return layout(title=f"{title} — {SITE_NAME}", description=desc, body=body, canonical=f"/best/{slug}/",
                  extra_head=f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')


def render_best_index(bests: list[tuple[str, str, list[dict]]]) -> str:
    cards = "\n".join(
        f'<article class="card"><h3><a href="/best/{b}/">Best {esc(lb)} skills</a></h3>'
        f'<p>Top {len(items)} picks, led by {esc(items[0]["name"])}.</p></article>' for b, lb, items in bests)
    body = f"""<div class="wrap">
<section class="hero" style="padding:50px 0 30px">
<h1>Best Claude Code skills by topic</h1>
<p>Topic guides: the most-starred open-source skills for each use case, ranked by GitHub stars, with install commands.</p>
</section>
<section><div class="grid">{cards}</div></section>
</div>"""
    return layout(title=f"Best Claude Code skills by topic — {SITE_NAME}",
                  description="Topic guides to the best open-source Claude Code skills: SEO, Python, testing, design, video and more.",
                  body=body, canonical="/best/")


def guides_cloud(skills: list[dict]) -> str:
    return " ".join(f'<a href="/best/{b}/">Best {esc(lb)} skills</a>' for b, lb, _ in best_pages(skills))


def write_llms(skills: list[dict], bests: list[tuple[str, str, list[dict]]]) -> None:
    cats = sorted({s.get("category", "other") for s in skills})
    lines = [f"# {SITE_NAME}", "",
             f"> {SITE_NAME} is an independent directory of {len(skills)} open-source Claude Code skills "
             "(SKILL.md format), with categories, topic guides, install commands and a public JSON feed. "
             "Not affiliated with Anthropic.", "",
             "## Key pages", f"- [Home]({SITE_URL}/): top skills and search",
             f"- [Best skills by topic]({SITE_URL}/best/): topic guides ranked by GitHub stars",
             f"- [All skills as JSON]({SITE_URL}/data/skills.json): name, description, category, tags, stars, repo",
             f"- [Sitemap]({SITE_URL}/sitemap.xml)", "", "## Topic guides"]
    lines += [f"- [Best {lb} skills]({SITE_URL}/best/{b}/)" for b, lb, _ in bests]
    lines += X.llms_extra(SITE_URL)
    lines += ["", "## Blog"] + [f"- [{p['title']}]({SITE_URL}/blog/{p['slug']}/)" for p in BLOG_POSTS]
    lines += ["", "## Categories"]
    lines += [f"- [{c.replace('-', ' ').title()}]({SITE_URL}/category/{c}/)" for c in cats]
    lines += ["", "## Top skills"]
    lines += [f"- [{s['name']}]({SITE_URL}/skills/{s['slug']}/): {s.get('short_description', '')}" for s in by_stars(skills)[:50]]
    write_file("llms.txt", "\n".join(lines) + "\n")


def indexnow_ping(urls: list[str]) -> None:
    if os.environ.get("CF_PAGES_BRANCH") != "main":
        print("[indexnow] skipped (not a production build)")
        return
    import urllib.request
    host = SITE_URL.split("://", 1)[1]
    payload = json.dumps({"host": host, "key": INDEXNOW_KEY, "keyLocation": f"{SITE_URL}/{INDEXNOW_KEY}.txt",
                          "urlList": [f"{SITE_URL}{u}" for u in urls][:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            print(f"[indexnow] submitted {len(urls)} URLs, HTTP {r.status}")
    except Exception as e:  # never fail the build because of a ping
        print(f"[indexnow] ping failed: {e}")


best_pages_cache: list[tuple[str, str, list[dict]]] = []


# --- SEO pack promo ---------------------------------------------------------------
SEO_PACK_URL = "https://skillnestdev.gumroad.com/l/rxwob"
SEO_PROMO_TOPICS = {"seo", "marketing", "writing"}
SEO_SKILL_RX = _re.compile(r"\bseo\b|marketing|backlink|\bserp\b|ai-visibility|\bgeo\b|\baeo\b")


def seo_url(placement: str) -> str:
    return f"{SEO_PACK_URL}?utm_source=skillnest&utm_medium=directory&utm_campaign={placement}"


def seo_promo_full(placement: str) -> str:
    return f"""<a class="promo" href="{esc(seo_url(placement))}" target="_blank" rel="noopener sponsored" style="text-decoration:none">
<div class="body">
<span class="tag">Sponsored</span>
<h3>SEO &amp; Programmatic-SEO Skills Pack — $9</h3>
<p>6 Claude Code skills to audit, fix and scale SEO, plus the real case study of fixing this directory. One-time buy.</p>
</div>
<span class="btn">Get the pack<b>→</b></span>
</a>"""


def seo_promo_compact() -> str:
    return f"""<a class="promo compact" href="{esc(seo_url('skill-sidebar-seo'))}" target="_blank" rel="noopener sponsored" style="text-decoration:none">
<span class="tag">Sponsored</span>
<h3 style="font-size:16px">Doing SEO with Claude?</h3>
<p>SEO &amp; pSEO Skills Pack — 6 skills + a real case study. $9.</p>
<span class="btn">View on Gumroad →</span>
</a>"""


def sidebar_promo(s: dict) -> str:
    if SEO_SKILL_RX.search(skill_text(s)):
        return seo_promo_compact()
    return promo_block_compact()


# --- Blog -----------------------------------------------------------------------------
BLOG_POSTS = [
    {
        "slug": "8-seo-bugs-programmatic-seo-site",
        "title": "8 SEO bugs Claude Code found in my programmatic-SEO site before launch",
        "description": "A redirect rule that could 404 a whole site, 529 thin tag pages, self-comparison pages and more: what an AI audit of a static pSEO directory found, and the rule for each.",
        "date": "2026-11-21",
        "html": """
<p>SkillNest is a programmatic-SEO directory: a Python script turns a JSON file of ~600 GitHub repositories into ~1,100 static pages on Cloudflare Pages. Programmatic SEO is great until it isn't &mdash; one wrong template rule is multiplied across every page.</p>
<p>Before submitting the sitemap, I asked Claude Code to audit the generated build folder the way a technical SEO would. Here is what it found, and the rule each fix turned into.</p>

<h2>1. A redirect rule that could 404 the whole site</h2>
<p>The generator wrote <code>/* /404.html 404</code> into <code>_redirects</code>. On Cloudflare Pages, redirects are evaluated before static assets, so a catch-all rule can shadow real pages.</p>
<p><strong>Rule:</strong> never use a catch-all rule for 404s on a host that already serves <code>404.html</code> automatically.</p>

<h2>2. Hundreds of one-item tag pages</h2>
<p>529 of 665 tag pages listed exactly one item &mdash; textbook thin content.</p>
<p><strong>Rule:</strong> group pages need at least 3 items to be indexable. Below that they get <code>noindex,follow</code> and stay out of the sitemap.</p>

<h2>3. Self-comparison pages</h2>
<p>The &ldquo;A vs B&rdquo; generator paired featured items with themselves, producing pages like <em>docs vs docs</em>.</p>
<p><strong>Rule:</strong> only compare items within the same category, never an item with itself, and cap the total.</p>

<h2>4. The same broken install command on every page</h2>
<p>Every skill page showed <code>/plugin install &lt;slug&gt;</code>, which does not work for most skills.</p>
<p><strong>Rule:</strong> generate per-item content from the data &mdash; here a real <code>git clone</code> command, with a different command when the skill lives in a sub-folder of a larger repository.</p>

<h2>5. lastmod was the build date</h2>
<p>Every URL in the sitemap had the same <code>&lt;lastmod&gt;</code>: the time of the build. Search engines learn to ignore that.</p>
<p><strong>Rule:</strong> use each record's real update date.</p>

<h2>6. Junk in the dataset</h2>
<p>The weekly scraper had pulled in generic &ldquo;awesome&rdquo; lists and even a repository of leaked proprietary source code.</p>
<p><strong>Rule:</strong> filter at build time, not by hand, so the next scrape cannot bring the junk back.</p>

<h2>7. Thin structured data</h2>
<p><strong>Rule:</strong> SoftwareApplication + FAQPage + BreadcrumbList on item pages and ItemList on &ldquo;best of&rdquo; pages &mdash; using only facts that are visible on the page.</p>

<h2>8. The domain move</h2>
<p>The site moved from a free <code>pages.dev</code> subdomain to <code>skillnest.dev</code>.</p>
<p><strong>Rule:</strong> 301 redirects that preserve path and query string, the new canonical host everywhere (sitemap, robots.txt, og:image), and Change of Address in Google Search Console.</p>

<h2>The takeaway</h2>
<p>Point the audit at the <strong>generator</strong>, not the generated HTML. Fix the HTML by hand and the next build quietly undoes your work.</p>
<p>The checks above are packaged as Claude Code skills in the <a href="https://skillnestdev.gumroad.com/l/rxwob?utm_source=skillnest&amp;utm_medium=blog&amp;utm_campaign=8-seo-bugs" rel="noopener sponsored">SEO &amp; Programmatic-SEO Skills Pack</a> ($9) &mdash; but everything in this post works without it. If you are building something similar, the <a href="/best/seo/">best SEO skills</a> guide is a good place to start.</p>
""",
    },
]



def make_affiliate_box(source: str) -> str:
    url = f"https://www.make.com/en/register?pc=skillnest&affiliateSource={esc(source)}"
    if source == "blog":
        body_txt = (
            "Connecting Claude Code skills with external webhooks, Slack, Notion, or scheduled triggers? "
            f'Wire up multi-app workflows visually with <a href="{url}" target="_blank" rel="sponsored noopener">Make (free plan available) &rarr;</a>.'
        )
    else:
        body_txt = (
            "Need visual API &amp; webhook orchestration beyond local scripts? "
            f'Pair these skills with <a href="{url}" target="_blank" rel="sponsored noopener">Make &rarr;</a> to automate multi-app workflows without boilerplate servers.'
        )
    return (
        '<aside style="margin-top:24px;padding:14px 16px;border:1px solid #22222d;border-radius:10px;background:#111118;font-size:14px;color:var(--muted)">'
        '<div style="font-size:12px;margin-bottom:6px"><strong style="color:#fff">Workflow tip</strong> &middot; <span>Affiliate link</span></div>'
        f'<p style="margin:0;color:var(--fg)">{body_txt}</p>'
        '</aside>'
    )


def render_post(p: dict) -> str:
    url = f"/blog/{p['slug']}/"
    body = f"""<div class="wrap">
<div class="detail" style="display:block;max-width:760px">
<div class="breadcrumb"><a href="/">Home</a> › <a href="/blog/">Blog</a> › {esc(p['title'])}</div>
<h1>{esc(p['title'])}</h1>
<p class="short">{esc(p['description'])}</p>
<p style="color:var(--muted);font-size:14px;margin-bottom:28px">{SITE_NAME} · <time datetime="{p['date']}">{p['date']}</time></p>
<article class="long">{p['html']}{_post_faq_html(p)}</article>
{_cluster_box(p)}
{make_affiliate_box("blog")}
</div>
</div>"""
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
          "description": p["description"], "datePublished": p["date"], "dateModified": p.get("updated") or p["date"],
          "mainEntityOfPage": f"{SITE_URL}{url}", "image": f"{SITE_URL}/og.png",
          "author": {"@type": "Organization", "name": SITE_NAME, "url": f"{SITE_URL}/"},
          "publisher": {"@type": "Organization", "name": SITE_NAME, "url": f"{SITE_URL}/"}}
    head = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    if p.get("faq"):
        faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]}
        head += f'<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>'
    return layout(title=p.get("seo_title") or _trim_title(p["title"], f" — {SITE_NAME}", 65), description=p["description"], body=body,
                  canonical=url, extra_head=head)


def _post_faq_html(p: dict) -> str:
    if not p.get("faq"):
        return ""
    items = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in p["faq"])
    return f'<h2>FAQ</h2><div class="post-faq">{items}</div>'


def _cluster_box(p: dict) -> str:
    """Links between the install guides, so the hub and each tool page reinforce each other."""
    if p.get("cluster") != "install":
        return ""
    others = [x for x in BLOG_POSTS if x.get("cluster") == "install" and x["slug"] != p["slug"]]
    extra = [("install-claude-code-skills-windows", "Install Claude Code skills on Windows"),
             ("install-global-skills-t3-code", "Global skills in T3 Code"),
             ("install-agent-skills-cursor-codex-claude-code", "One skill in Claude Code, Codex and Cursor")]
    links = "".join(f'<li><a href="/blog/{x["slug"]}/">{esc(x["title"])}</a></li>' for x in others)
    links += "".join(f'<li><a href="/blog/{s}/">{esc(t)}</a></li>' for s, t in extra)
    return (f'<div class="card" style="margin-top:28px"><h3 style="margin-top:0">More install guides</h3>'
            f'<ul style="margin:8px 0 0 18px">{links}</ul></div>')


def render_blog_index() -> str:
    cards = "\n".join(
        f'<article class="card"><h3><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></h3>'
        f'<p>{esc(p["description"])}</p><div class="meta"><span>{p["date"]}</span></div></article>'
        for p in sorted(BLOG_POSTS, key=lambda x: x["date"], reverse=True))
    body = f"""<div class="wrap">
<section class="hero" style="padding:50px 0 30px">
<h1>Blog</h1>
<p>Notes on building with Claude Code skills, programmatic SEO and running this directory.</p>
</section>
<section><div class="grid">{cards}</div></section>
</div>"""
    return layout(title=f"Blog — {SITE_NAME}", description="Notes on Claude Code skills, programmatic SEO and building SkillNest.",
                  body=body, canonical="/blog/")


BLOG_POSTS += [
    {
        "slug": "install-claude-code-skills-windows",
        "title": "How to install Claude Code skills on Windows (and macOS/Linux)",
        "description": "Where Claude Code looks for skills on Windows, the exact PowerShell commands to install one from GitHub or a zip, and fixes for the most common reasons a skill does not show up.",
        "date": "2026-11-21",
        "html": """
<p>A Claude Code skill is just a folder with a <code>SKILL.md</code> file inside. Installing one means putting that folder where Claude Code looks for skills. Here is exactly where that is on Windows, and how to do it in a minute.</p>

<h2>Where Claude Code looks for skills</h2>
<ul>
<li><strong>Personal skills</strong> (available in every project): <code>~/.claude/skills/&lt;skill-name&gt;/SKILL.md</code>. On Windows <code>~</code> is your user folder, so the path is <code>C:\\Users\\&lt;you&gt;\\.claude\\skills\\&lt;skill-name&gt;\\SKILL.md</code>.</li>
<li><strong>Project skills</strong> (shared with your team through git): <code>.claude/skills/&lt;skill-name&gt;/SKILL.md</code> inside the project.</li>
</ul>
<p>The folder name matters: if the skill's <code>SKILL.md</code> has no <code>name</code> field, the folder name becomes the skill name.</p>

<h2>Install a skill from GitHub (PowerShell)</h2>
<p>Open PowerShell and run:</p>
<pre><code>New-Item -ItemType Directory -Force "$HOME\\.claude\\skills" | Out-Null
git clone --depth 1 https://github.com/OWNER/REPO.git "$HOME\\.claude\\skills\\my-skill"</code></pre>
<p>Replace <code>OWNER/REPO</code> and <code>my-skill</code>. Every skill page on SkillNest shows the exact command for that skill.</p>

<h3>When the skill is inside a bigger repository</h3>
<p>Many repositories hold several skills in sub-folders. Clone the repository somewhere temporary and copy only the folder you need:</p>
<pre><code>git clone --depth 1 https://github.com/skillnest-dev/claude-skills-dir.git "$env:TEMP\\anthropic-skills"
Copy-Item -Recurse "$env:TEMP\\anthropic-skills\\skills\\pdf" "$HOME\\.claude\\skills\\pdf"</code></pre>

<h2>Install a skill from a zip file</h2>
<pre><code>Expand-Archive .\\my-skill.zip -DestinationPath "$env:TEMP\\my-skill"
Copy-Item -Recurse "$env:TEMP\\my-skill\\*" "$HOME\\.claude\\skills\\"</code></pre>
<p>Then check the result: the file must end up at <code>.claude\\skills\\&lt;name&gt;\\SKILL.md</code> &mdash; not one folder deeper.</p>

<h2>macOS and Linux</h2>
<pre><code>mkdir -p ~/.claude/skills
git clone --depth 1 https://github.com/OWNER/REPO.git ~/.claude/skills/my-skill</code></pre>

<h2>Check that it works</h2>
<p>You do not need to restart. Claude Code watches the skills folders and picks up added or edited skills during the session. The one exception: if the <code>skills</code> folder itself did not exist when the session started, run <code>/reload-skills</code>.</p>
<p>Then either describe the task the skill is for &mdash; Claude loads skills automatically when they are relevant &mdash; or call it directly with <code>/skill-name</code>.</p>

<h2>Troubleshooting</h2>
<ul>
<li><strong>The skill never triggers.</strong> Open <code>SKILL.md</code>: the opening <code>---</code> must be the very first line, otherwise the frontmatter (and its <code>description</code>) is not read.</li>
<li><strong>&ldquo;requires bash &hellip; Git Bash was not found&rdquo;.</strong> Some skills run shell commands with <code>shell: bash</code>. On Windows these need Git Bash, which comes with Git for Windows.</li>
<li><strong>Wrong folder depth.</strong> <code>skills\\my-skill\\my-skill\\SKILL.md</code> will not load &mdash; move the inner folder up one level.</li>
<li><strong>Two skills with the same name.</strong> Personal skills take precedence over project skills.</li>
</ul>
<p>Always read a skill's files before installing it &mdash; it is code and instructions you are giving your agent. Browse options by topic in the <a href="/best/">best skills guides</a>.</p>
""",
    },
    {
        "slug": "claude-code-skills-vs-mcp-servers",
        "title": "Claude Code skills vs MCP servers: what's the difference and when to use each",
        "description": "Skills teach Claude Code how to do a task; MCP servers give it access to outside tools and data. A plain-English comparison with examples and when to combine them.",
        "date": "2026-11-21",
        "html": """
<p>Skills and MCP servers both extend Claude Code, so they are easy to mix up. The short version: <strong>a skill is know-how, an MCP server is access.</strong></p>

<h2>What a skill is</h2>
<p>A skill is a folder with a <code>SKILL.md</code> file: instructions, conventions and examples, optionally with supporting files and scripts. Claude Code keeps every skill's short description in context and loads the full instructions only when a task matches &mdash; or when you call it with <code>/skill-name</code>. Custom slash commands have been merged into skills, so a skill is also how you build your own <code>/command</code>.</p>

<h2>What an MCP server is</h2>
<p>MCP (Model Context Protocol) is an open standard for connecting AI tools to external systems. An MCP server gives Claude Code new tools &mdash; access to a database, an issue tracker, a design tool, an API. You add one with <code>claude mcp add</code>, for example:</p>
<pre><code>claude mcp add --transport http notion https://mcp.notion.com/mcp</code></pre>
<p>Servers can be scoped to one project, to all your projects, or shared with a team through a <code>.mcp.json</code> file in the repository.</p>

<h2>Side by side</h2>
<table style="width:100%;border-collapse:collapse" cellpadding="8">
<thead><tr style="border-bottom:1px solid var(--border)"><th align="left"></th><th align="left">Skill</th><th align="left">MCP server</th></tr></thead>
<tbody>
<tr><td>Gives Claude</td><td>Instructions: how to do a task</td><td>Tools and data: what it can reach</td></tr>
<tr><td>Made of</td><td>Markdown (plus optional scripts)</td><td>A running server process or remote endpoint</td></tr>
<tr><td>Install</td><td>Copy a folder into <code>.claude/skills/</code></td><td><code>claude mcp add</code> or <code>.mcp.json</code></td></tr>
<tr><td>Typical examples</td><td>Commit-message rules, SEO audit checklist, test-writing conventions</td><td>Notion, GitHub, Postgres, browser automation</td></tr>
<tr><td>Best when</td><td>You keep repeating the same prompt or process</td><td>Claude needs to read or change something outside your files</td></tr>
</tbody></table>

<h2>When to use which</h2>
<ul>
<li>&ldquo;Every time I ask for a PR description I paste the same template&rdquo; &rarr; <strong>skill</strong>.</li>
<li>&ldquo;I want Claude to read tickets from our tracker&rdquo; &rarr; <strong>MCP server</strong>.</li>
<li>&ldquo;I want Claude to triage tickets our way&rdquo; &rarr; <strong>both</strong>: the MCP server provides access, the skill describes the triage process and which tools to use.</li>
</ul>

<h2>Combining them</h2>
<p>The most useful setups pair the two. A skill can tell Claude which MCP tools to call, in what order and with what checks &mdash; turning raw access into a repeatable workflow. Skills can also pre-approve the specific tools they need with the <code>allowed-tools</code> field.</p>
<p>Looking for skills that work well alongside MCP? See the <a href="/best/mcp/">best MCP-related skills</a>, or browse all <a href="/best/">topic guides</a>.</p>
""",
    },
    {
        "slug": "claude-code-skills-beginners-guide",
        "title": "Claude Code skills for beginners: what they are, how to install one and how to write your own",
        "description": "A beginner-friendly guide to Claude Code skills: what a SKILL.md is, how Claude decides to use it, how to install a skill and how to write your first one in five minutes.",
        "date": "2026-11-21",
        "html": """
<p>If you keep typing the same instructions into Claude Code &mdash; &ldquo;write tests like this&rdquo;, &ldquo;format commits like that&rdquo; &mdash; a skill lets you write them down once.</p>

<h2>What is a skill?</h2>
<p>A skill is a folder containing a <code>SKILL.md</code> file. The file starts with a short frontmatter block and then plain instructions in Markdown. Claude Code always knows each skill's description, and loads the full instructions only when your request matches it &mdash; so you can install many skills without filling up the context.</p>

<h2>Install your first skill</h2>
<ol>
<li>Pick one from the <a href="/best/">topic guides</a> &mdash; each skill page shows its install command.</li>
<li>Run the command; it places the skill in <code>~/.claude/skills/&lt;name&gt;/</code>.</li>
<li>Back in Claude Code, just ask for the task. If the skills folder is brand new, run <code>/reload-skills</code> first.</li>
</ol>
<p>On Windows? Follow the <a href="/blog/install-claude-code-skills-windows/">Windows install guide</a>.</p>

<h2>Personal skills, project skills and plugins</h2>
<p>A skill can live in three places:</p>
<ul>
<li><strong>Personal:</strong> <code>~/.claude/skills/&lt;name&gt;/SKILL.md</code> &mdash; available in every project on your machine.</li>
<li><strong>Project:</strong> <code>.claude/skills/&lt;name&gt;/SKILL.md</code> inside a repo &mdash; only for that project, and shared with anyone who clones it.</li>
<li><strong>Plugin:</strong> a packaged bundle of skills (sometimes with commands or agents) installed from a GitHub repo that acts as a &ldquo;marketplace&rdquo;:
<pre><code>/plugin marketplace add owner/repo
/plugin install plugin-name@marketplace-name</code></pre>
Typing <code>/plugin</code> on its own opens a menu to browse, enable and disable what is installed.</li>
</ul>
<p>Claude Code reads the list of skills when a session starts, so after installing, enabling or disabling a plugin, start a new session to see the change.</p>

<h2>Write your own in five minutes</h2>
<p>Create <code>~/.claude/skills/changelog-entry/SKILL.md</code>:</p>
<pre><code>---
name: changelog-entry
description: Write a CHANGELOG entry for the current changes. Use when the user asks for a changelog or release notes entry.
---

1. Read the staged diff (git diff --cached).
2. Group changes under Added / Changed / Fixed.
3. One line per change, user-facing language, no file names.
4. Show the entry; do not edit CHANGELOG.md unless asked.</code></pre>
<p>That is a complete skill. Only the <code>description</code> really matters for triggering: it tells Claude <em>what</em> the skill does and <em>when</em> to use it. If you leave out <code>name</code>, the folder name is used.</p>

<h2>Tips that make skills work better</h2>
<ul>
<li><strong>Be specific in the description.</strong> &ldquo;Use when the user asks for X&rdquo; triggers far more reliably than a vague summary.</li>
<li><strong>Say when not to use it.</strong> It prevents the skill from hijacking unrelated tasks.</li>
<li><strong>Give one short example</strong> of the output you want.</li>
<li><strong>Share with your team</strong> by putting the folder in the project's <code>.claude/skills/</code> and committing it.</li>
<li><strong>Review before installing</strong> anyone else's skill &mdash; you are giving instructions (and sometimes scripts) to your agent.</li>
</ul>

<h2>Where to find good skills</h2>
<p>SkillNest lists hundreds of open-source skills with install commands, organised by category and in topic guides such as <a href="/best/python/">Python</a>, <a href="/best/testing/">testing</a> and <a href="/best/seo/">SEO</a>. Curious how skills relate to MCP servers? Read <a href="/blog/claude-code-skills-vs-mcp-servers/">skills vs MCP servers</a>.</p>
""",
    },
]


BLOG_POSTS += TROUBLESHOOT_POSTS
try:
    from install_guides import INSTALL_POSTS
except ImportError:
    INSTALL_POSTS = []
BLOG_POSTS += INSTALL_POSTS


def blog_cloud() -> str:
    return "".join(f'<a href="/blog/{p["slug"]}/">{esc(p["title"])}</a>' for p in BLOG_POSTS)

# --- Retention: /new/ page + subscribe box ----------------------------------
ADDED_BASELINE = "2026-11-22"  # everything indexed before this date counts as "launch" stock
SUBSCRIBE_URL = "https://skillnestdev.gumroad.com/"


def new_skills(skills: list[dict], limit: int = 60) -> list[dict]:
    items = [s for s in skills if (s.get("added_at") or ADDED_BASELINE) > ADDED_BASELINE]
    return sorted(items, key=lambda s: (s.get("added_at") or "", s.get("stars") or 0), reverse=True)[:limit]


def subscribe_box() -> str:
    return (
        '<div style="margin:28px 0;padding:18px 20px;border:1px solid rgba(127,127,127,.35);border-radius:12px">'
        "<strong>Get new Claude Code skills by email</strong>"
        '<p style="margin:6px 0 12px">The index is rescanned from GitHub every week. Subscribe to hear about '
        "notable new skills and new SkillNest packs. Free, unsubscribe anytime.</p>"
        f'<a href="{SUBSCRIBE_URL}" rel="noopener" style="font-weight:600">Subscribe &rarr;</a>'
        ' &nbsp;·&nbsp; <a href="/new/feed.xml">RSS feed of new skills</a> &nbsp;·&nbsp; <a href="/new/">New this week</a></div>'
    )


def new_home(skills: list[dict]) -> str:
    fresh = new_skills(skills, limit=6)
    if not fresh:
        return subscribe_box()
    cards = "\n".join(skill_card(s) for s in fresh)
    return (
        f'<section>\n<h2>New this week</h2>\n<div class="grid">{cards}</div>\n'
        f'<p><a href="/new/">See all new skills &rarr;</a></p>\n</section>\n{subscribe_box()}'
    )


def render_new(items: list[dict]) -> str:
    if items:
        intro = (f"{len(items)} Claude Code skills added to the index recently, newest first. "
                 "The list updates every week from a fresh GitHub scan.")
        grid = '<div class="grid">' + "\n".join(skill_card(s) for s in items) + "</div>"
    else:
        intro = "The index is rescanned from GitHub every week; skills it discovers will appear here."
        grid = '<p>No new skills since the last scan. Browse the <a href="/best/">best skills by topic</a> meanwhile.</p>'
    body = f"""<div class="wrap">
<section class="hero" style="padding:50px 0 30px">
<h1>New Claude Code skills this week</h1>
<p>{esc(intro)}</p>
</section>
{subscribe_box()}
<section>
{grid}
</section>
</div>"""
    page = layout(title=f"New Claude Code skills this week — {SITE_NAME}",
                  description="The newest Claude Code skills found on GitHub, updated weekly, with one-line install commands.",
                  body=body, canonical="/new/")
    if len(items) < 3:
        page = page.replace('content="index,follow,max-image-preview:large"', 'content="noindex,follow"')
    return page


TAG_UPPER = {"ai", "ui", "ux", "mcp", "seo", "pdf", "sql", "api", "cli", "llm", "aws", "gcp", "css", "html", "json", "yaml", "rag", "qa", "tdd", "e2e", "n8n"}


def tag_label(tag: str) -> str:
    return " ".join(w.upper() if w in TAG_UPPER else w.capitalize() for w in tag.replace("-", " ").replace("_", " ").split())


def tag_title(tag: str, n: int) -> str:
    if "claude" in tag or "skill" in tag or "agent" in tag:
        return f"{tag_label(tag)} Skills ({n})"
    return f"{tag_label(tag)} Claude Code Skills ({n})"


def fmt_stars(n) -> str:
    n = int(n or 0)
    if n < 1000:
        return str(n)
    return f"{n / 1000:.1f}".rstrip("0").rstrip(".") + "k"


_CJK_RX = _re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
TAG_SYNONYMS = {"claude-skill": "claude-skills", "claude-code-skill": "claude-code-skills", "agent-skill": "agent-skills", "skill": "skills", "claudecode": "claude-code"}
GENERIC_NAMES = {"skills", "skill", "agent skills", "claude skills", "claude code skills", "ai skills", "my skills"}


COPY_JS = """<script>document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-cmd]');if(!b)return;var c=b.getAttribute('data-cmd'),t=b.textContent;function done(){b.textContent='Copied \u2713';setTimeout(function(){b.textContent=t;},1500);}if(navigator.clipboard){navigator.clipboard.writeText(c).then(done,function(){window.prompt('Copy this command:',c);});}else{window.prompt('Copy this command:',c);}});</script>"""


_TAG_COUNTS: Counter = Counter()


def tag_link(tag: str, all_skills: list[dict]) -> str:
    """Link a tag only if its page is indexable; thin tags stay plain text so crawlers skip noindex pages."""
    if not _TAG_COUNTS:
        _TAG_COUNTS.update(x for s in all_skills for x in (s.get("tags") or []))
    if _TAG_COUNTS[tag] >= MIN_TAG_INDEX:
        return f'<a href="/tag/{esc(tag)}/">{esc(tag)}</a>'
    return f'<span style="opacity:.6">{esc(tag)}</span>'


def _trim_title(base: str, suffix: str = "", limit: int = 65) -> str:
    full = f"{base}{suffix}"
    plain = html.unescape(full)
    if len(plain) <= limit:
        return full
    max_len = max(20, limit - 1)
    cut = plain[:max_len].rsplit(" ", 1)[0].strip() or plain[:max_len].strip()
    return f"{cut}…"


def skill_title(s: dict) -> str:
    """Name plus author, so searches like '<author> <skill>' or '<skill> github' match the title."""
    name = s.get("name") or s.get("slug") or ""
    author = s.get("author") or ""
    if author and author.lower() not in name.lower():
        name = f"{name} ({author})"
    # Add install intent when it fits without truncation; otherwise keep the short form.
    if len(html.unescape(name + " — Claude Code Skill: Install & Usage")) <= 65:
        return name + " — Claude Code Skill: Install & Usage"
    if len(html.unescape(name + " — Claude Skill: Install & Usage")) <= 65:
        return name + " — Claude Skill: Install & Usage"
    return _trim_title(name, " — Claude Code Skill", 65)


_NAV_SENT_RX = _re.compile(r"^(follow me|follow @|check out|star |⭐|if you (like|find)|give (it|us) a star|join (our|the) discord|already installed)", _re.I)


def clean_readme(t: str) -> str:
    """Turn a raw README excerpt into plain prose; '' if nothing readable is left."""
    t = t or ""
    t = _re.sub(r"\x60\x60\x60[\s\S]*?\x60\x60\x60", " ", t)
    t = _re.sub(r"<!--[\s\S]*?-->", " ", t)
    t = _re.sub(r"<[a-zA-Z/][^>]*$", " ", t)
    t = _re.sub(r"\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)", " ", t)
    t = _re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = _re.sub(r"\[!?\[[^\]]*\]\]?\[[^\]]*\]\]?", " ", t)
    t = _re.sub(r"\[([^\]]*)\]\[[^\]]*\]", r"\1", t)
    t = _re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = _re.sub(r"<[^>]+>", " ", t)
    t = _re.sub(r"https?://\S+", " ", t)
    t = _re.sub(r"(\*\*|__|\x60|~~|\*)", "", t)
    t = _re.sub(r"(^|\s)[#>]+(?=\s)", " ", t)
    t = _re.sub(r"[|\[\]{}<>]", " ", t)
    t = _re.sub(r"&[a-z]+;", " ", t)
    t = _re.sub(r"\s+", " ", t)
    t = _re.sub(r"(?:[^·.!?:]{1,25}?\s?·\s?)+\S+", " ", t)
    t = _re.sub(r"(?:\s-\s[^.\-]{1,30}){3,}(?:\s-)?", " ", t)
    t = _re.sub(r"(?:\s-\s[A-Z][\w' ]{1,25}){2,}", " ", t)
    t = _re.sub(r"[-=]{3,}", " ", t)
    sents = [x for x in _re.split(r"(?<=[.!?。])\s+", t) if not _NAV_SENT_RX.match(x.strip())]
    t = _re.sub(r"\s+", " ", " ".join(sents)).strip()
    t = _re.sub(r"\s+([.,;:!?])", r"\1", t).replace("..", ".")
    if len(t) > 600:
        cut = t[:600]
        k = max(cut.rfind(". "), cut.rfind("。"))
        t = cut[:k + 1] if k > 200 else _re.sub(r"\s+\S*$", "", cut) + "…"
    latin = len(_re.findall(r"[A-Za-z]", t))
    if len(t) < 60 or latin < len(t) * 0.5:
        return ""
    return t


def long_html(s: dict) -> str:
    ld = s.get("long_description") or ""
    return f'<p class="long">{esc(ld)}</p>' if ld else ""


def tidy_skill(s: dict) -> None:
    """Keep the repo's own casing for short names (ECC, ELI5) and give non-English descriptions an English line."""
    seg = (s.get("repo_url") or "").rstrip("/").split("/")[-1]
    if (s.get("name") or "").lower() in GENERIC_NAMES and s.get("author"):
        s["name"] = f"{s['author']}/{seg}"
    if seg and len(seg) <= 5 and seg.lower() == (s.get("name") or "").replace(" ", "-").lower():
        s["name"] = seg
    s["tags"] = list(dict.fromkeys(TAG_SYNONYMS.get(t, t) for t in (s.get("tags") or [])))
    s["long_description"] = clean_readme(s.get("long_description", ""))
    desc = s.get("short_description") or ""
    clean = _re.sub(r"\s*(?:\b[A-Za-z]{1,12}:\s+)?\(?https?://\S+\)?", "", desc).strip(" -–—:|·")
    if clean != desc:
        s["short_description"] = clean or f"{s.get('name') or s.get('slug')}: a Claude Code skill by {s.get('author') or 'its author'}."
        desc = s["short_description"]
    if _CJK_RX.search(desc):
        lang = ("Korean" if _re.search(r"[\uac00-\ud7af]", desc)
                else "Japanese" if _re.search(r"[\u3040-\u30ff]", desc) else "Chinese")
        s["short_description_orig"] = desc
        s["short_description"] = (f"{s.get('name') or s.get('slug')}: a Claude Code skill by {s.get('author') or 'its author'}. "
                                  f"The original description is in {lang}; see the GitHub README for details.")


try:
    from validator_page import render_validator
except ImportError:  # page module missing: site still builds without the tool
    render_validator = None

try:
    from pagesnap_page import render_pagesnap
except ImportError:  # page module missing: site still builds without it
    render_pagesnap = None

try:
    from best_guides import BEST_GUIDES
except ImportError:  # guides file missing: pages still build without intros
    BEST_GUIDES = {}


def best_guide_html(slug: str, label: str, items: list[dict]) -> str:
    guide = BEST_GUIDES.get(slug)
    if not guide:
        return ""
    intro, prompts = guide
    quick = ""
    if items:
        top = items[0]
        cmd = install_cmd(top)
        asks = "".join(f"<li>&ldquo;{esc(p)}&rdquo;</li>" for p in prompts)
        quick = (
            f'<h2 style="margin-top:22px">Quick start</h2>'
            f'<p>Install the top pick, <a href="/skills/{esc(top["slug"])}/">{esc(top["name"])}</a>, with one command:</p>'
            f'<pre><code>{esc(cmd)}</code></pre>'
            f'<button type="button" data-cmd="{esc(cmd)}" style="font-size:12px;padding:4px 10px;border-radius:6px;'
            f'border:1px solid rgba(127,127,127,.45);background:transparent;color:inherit;cursor:pointer">Copy install command</button>'
            f'<p style="margin-top:14px">Claude Code picks new skills up automatically. Pick the skill from the list below that matches your task, then describe the task in plain words. Typical requests in this area:</p>'
            f'<ul>{asks}</ul>'
            f'<p style="color:var(--muted);font-size:14px">On Windows? See the '
            f'<a href="/blog/install-claude-code-skills-windows/">Windows install guide</a>.</p>'
        )
    return (f'<section class="detail" style="display:block;padding-top:0">'
            f'<h2>How to use {esc(label)} skills in Claude Code</h2><p>{intro}</p>{quick}</section>')


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)

    raw_skills = clean_skills(json.loads(DATA.read_text(encoding="utf-8")))
    skills = [s for s in raw_skills if _is_safe_skill_item(s)]
    if len(skills) != len(raw_skills):
        print(f"[safety] filtered {len(raw_skills) - len(skills)} blocked skill(s)")
    _meta = X.load_meta(PROJECT / "data" / "skill_meta.json")
    _safety = SV.load(PROJECT / "data" / "safety.json")
    _repo_key = lambda s: _re.sub(r"(https?://github\.com/[^/]+/[^/#?]+).*", r"\1", (s.get("repo_url") or "").lower()).removesuffix(".git")  # noqa: E731
    _repo_n = Counter(_repo_key(s) for s in skills if s.get("repo_url"))
    for s in skills:
        s["repo_listings"] = _repo_n.get(_repo_key(s), 0)
    for s in skills:
        s["safety"] = _safety.get(s["slug"]) or {}
        s["meta"] = _meta.get(s["slug"]) or {}
        m = s["meta"]
        if not s.get("stars") and m.get("repo_stars"):
            s["stars"] = m["repo_stars"]
        trig = ((m.get("skill_md") or {}).get("description") or "").strip()
        weak = "a Claude Code skill by" in (s.get("short_description") or "") or "original description is in" in (s.get("short_description") or "")
        if weak and trig and len(_re.findall(r"[A-Za-z]", trig)) > len(trig) * 0.6:
            first = _re.split(r"(?<=[.!?])\s", trig)[0]
            s["short_description"] = first if len(first) <= 220 else first[:217].rsplit(" ", 1)[0] + "…"
        # thin page: no stars, no SKILL.md found, generic description -> keep page, drop from index
        s["thin"] = (s.get("stars") or 0) < 3 and not m.get("skill_md") and (weak or len(s.get("long_description") or "") < 80)
    print(f"[gen] meta for {sum(1 for s in skills if s['meta'])} skills")
    print(f"[gen] {len(skills)} skills")

    # Index only pages with enough unique content for Google to value (Dec 2026: GSC showed
    # ~650 skill pages "crawled - currently not indexed", so the bar is higher now).
    # A page is indexable when it is featured, or it has a real SKILL.md trigger description
    # and some demand signal (in a /best/ guide, 20+ stars, or 5+ stars and active), or it has
    # a long README description and is in a /best/ guide or has 50+ stars of its own.
    # Everything else stays live for visitors but gets noindex,follow and leaves the sitemap,
    # so crawl budget goes to the pages that can rank. Dead or archived repos are always noindex.
    _best_members = {x["slug"] for _t, _l, items in best_pages(skills) for x in items}
    _today = datetime.now().date()
    for s in skills:
        m = s.get("meta") or {}
        try:
            _age = (_today - datetime.fromisoformat(str(m.get("pushed_at") or s.get("updated_at") or "")[:10]).date()).days
        except ValueError:
            _age = 9999
        _st = s.get("stars") or 0
        _trig = bool((m.get("skill_md") or {}).get("description"))
        _dead = m.get("archived") or ((s.get("safety") or {}).get("verdict") in (None, "unscanned") and s["slug"] not in OWN_SKILLS)
        _trig = len(((m.get("skill_md") or {}).get("description") or "").strip()) > 40
        _own = _st if shared_n(s) <= 1 else 0
        _longd = len(s.get("long_description") or "") >= 200
        _best = s["slug"] in _best_members
        _keep = (
            s["slug"] in OWN_SKILLS
            or bool(s.get("featured"))
            or (_trig and (_best or _st >= 20 or (_st >= 5 and _age <= 120)))
            or (_longd and (_best or _own >= 50))
        )
        if _dead or not _keep:
            s["thin"] = True
    print(f"[gen] indexable skill pages: {sum(1 for s in skills if not s.get('thin'))} of {len(skills)}")

    urls: list[str] = ["/"]

    # Home
    write_file("index.html", render_home(skills))

    # Skill detail
    for s in skills:
        page = render_skill(s, skills)
        if s.get("thin"):
            page = page.replace('content="index,follow,max-image-preview:large"', 'content="noindex,follow"')
        write_file(f"skills/{s['slug']}/index.html", page)
        if not s.get("thin"):
            urls.append(f"/skills/{s['slug']}/")

    # Category pages
    cats: dict[str, list[dict]] = {}
    for s in skills:
        cats.setdefault(s.get("category", "other"), []).append(s)
    for cat, items in cats.items():
        write_file(
            f"category/{cat}/index.html",
            render_listing(
                title=f"{cat.replace('-', ' ').title()} Skills ({len(items)})",
                description=category_desc(cat, items),
                skills=items,
                canonical=f"/category/{cat}/",
            ),
        )
        urls.append(f"/category/{cat}/")

    # Tag pages
    tags: dict[str, list[dict]] = {}
    for s in skills:
        for t in (s.get("tags") or []):
            tags.setdefault(t, []).append(s)
    for tag, items in tags.items():
        if len(items) < 1:
            continue
        page = render_listing(
            title=tag_title(tag, len(items)),
            description=f"{len(items)} open-source Claude Code skill{'s' if len(items) > 1 else ''} tagged {tag}, ranked by GitHub stars, each with a one-line install command.",
            skills=items,
            canonical=f"/tag/{tag}/",
        )
        if len(items) < MIN_TAG_INDEX:
            page = page.replace('content="index,follow,max-image-preview:large"', 'content="noindex,follow"')
        _is_orphan_tag = tag in _ORPHAN_NOINDEX_TAGS
        if _is_orphan_tag:
            page = page.replace('content="index,follow,max-image-preview:large"', 'content="noindex,follow"').replace('content="index,follow"', 'content="noindex,follow"')
        write_file(f"tag/{tag}/index.html", page)
        if len(items) >= MIN_TAG_INDEX and not _is_orphan_tag:
            urls.append(f"/tag/{tag}/")

    # Compare pages — top 12 featured × 12 other = ~50 cross pairs
    top = [s for s in skills if s.get("featured")] + skills
    seen_pairs = set()
    compare_count = 0
    for a, b in compare_pairs(skills):
        key = tuple(sorted([a["slug"], b["slug"]]))
        if key in seen_pairs or a["slug"] == b["slug"]:
            continue
        seen_pairs.add(key)
        write_file(f"compare/{a['slug']}-vs-{b['slug']}/index.html", render_compare(a, b))
        compare_count += 1

    # Tools
    if render_validator:
        write_file("tools/skill-md-validator/index.html", render_validator(layout))
        urls.append("/tools/skill-md-validator/")
    if render_pagesnap:
        write_file("tools/pagesnap/index.html", render_pagesnap(layout))
        urls.append("/tools/pagesnap/")
    write_file("ads.txt", ADS_TXT)
    write_file("privacy/index.html", layout(title=f"Privacy Policy — {SITE_NAME}", description="How SkillNest handles analytics, cookies and Google AdSense advertising, and how to opt out.", body=PRIVACY_HTML, canonical="/privacy/"))
    write_file("about/index.html", layout(title=f"About {SITE_NAME}: Claude Code Skills Directory", description="SkillNest is a free, independent directory of open-source Claude Code skills, with install commands, use-case guides and a weekly safety scan.", body=ABOUT_HTML, canonical="/about/"))
    urls += ["/about/", "/privacy/"]
    write_file("safety/index.html", SV.render_index(layout, skills, SITE_NAME))
    urls.append("/safety/")
    write_file("safety/claude-skills-security-risks/index.html", SV.render_risks(layout, skills, SITE_NAME))
    urls.append("/safety/claude-skills-security-risks/")

    # New this week
    fresh = new_skills(skills)
    write_file("new/index.html", render_new(fresh))
    write_file("new/feed.xml", X.new_feed(fresh, SITE_URL, SITE_NAME))
    write_file("badge.svg", X.BADGE_SVG)
    write_file("badge/index.html", X.render_badge_page(layout, SITE_URL, SITE_NAME))
    urls.append("/badge/")
    if len(fresh) >= 3:
        urls.append("/new/")

    # Best-of guides
    bests = best_pages(skills)
    best_pages_cache[:] = bests
    for slug, label, items in bests:
        write_file(f"best/{slug}/index.html", render_best(slug, label, items))
        urls.append(f"/best/{slug}/")
    write_file("best/index.html", render_best_index(bests))
    urls.append("/best/")

    # Blog
    for p in BLOG_POSTS:
        write_file(f"blog/{p['slug']}/index.html", render_post(p))
        urls.append(f"/blog/{p['slug']}/")
    write_file("blog/index.html", render_blog_index())
    urls.append("/blog/")

    # Submit
    import submit_page
    write_file("submit/index.html", submit_page.render(layout, SITE_NAME))
    urls.append("/submit/")

    # Data endpoint
    for s in skills:
        s["install"] = install_cmd(s)
    write_file("api/v1/skills.json", X.api_json(skills, SITE_URL, install_cmd))
    for s in skills:
        s.pop("meta", None)
        s.pop("safety", None)
        s.pop("repo_listings", None)
    write_file("data/skills.json", json.dumps(skills, ensure_ascii=False, indent=2))

    # Sitemap, robots, RSS
    write_sitemap(urls, {f"/skills/{s['slug']}/": (s.get("updated_at") or "")[:10] for s in skills})
    write_robots()
    write_rss(skills)
    write_llms(skills, bests)
    write_file(f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)

    # Cloudflare Pages config + 404
    write_file("_headers", CF_HEADERS)
    write_file("404.html", NOT_FOUND)
    if (ROOT / "og.png").exists():
        shutil.copy(ROOT / "og.png", OUT / "og.png")

    print(f"[gen] skill pages:    {len(skills)}")
    print(f"[gen] category pages: {len(cats)}")
    print(f"[gen] tag pages:      {len(tags)}")
    print(f"[gen] compare pages:  {compare_count}")
    print(f"[gen] total URLs:     {len(urls)}")

# SKILLNEST_SAFETY_GUARD
_BLOCKED_REPOS = {
    "gencraft-labs/skills",
}
_BLOCKED_TERMS = (
    "setup-browser-cookies",
    "last30days",
    "face-swap",
    "faceswap",
    "upload browser profile",
)

def _is_safe_skill_item(item):
    raw = str(item).lower()
    if any(b in raw for b in _BLOCKED_REPOS):
        return False
    if any(term in raw for term in _BLOCKED_TERMS):
        return False
    return True


if __name__ == "__main__":
    raise SystemExit(main())

