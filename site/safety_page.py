"""Safety scan display: per-skill section, card chip and the /safety/ methodology page.

Data comes from data/safety.json, written by scripts/scan_safety.py.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

ISSUES = "https://github.com/skillnest-dev/claude-skills-dir/issues/new"

VERDICTS = {
    "low": ("Low risk", "#16351f", "#86efac", "No risky patterns found in the skill's files."),
    "review": ("Review first", "#3a2e10", "#fcd34d", "Nothing malicious found, but it does things worth knowing before you install."),
    "high": ("High-risk patterns", "#3d1515", "#fca5a5", "The scan matched patterns often seen in malicious code. Read the flagged lines before installing."),
    "unscanned": ("Not scanned", "#1e1e2a", "#9aa0a6", "The scan could not read this skill's files."),
}

CSS = """<style>
.sv{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:20px;font-size:12px;font-weight:600}
.sv i{width:7px;height:7px;border-radius:50%;background:currentColor;display:inline-block}
.safety-box{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:18px 20px;margin:8px 0 4px}
.safety-box .head{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:8px}
.safety-box ul{margin:10px 0 0 18px}.safety-box li{margin:6px 0;font-size:14px}
.safety-box .sev{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;margin-right:6px}
.safety-box .sev.high{color:#fca5a5}.safety-box .sev.medium{color:#fcd34d}.safety-box .sev.info{color:var(--muted)}
.safety-box .snip{display:block;margin-top:3px;font-size:12.5px;color:var(--muted);overflow-wrap:anywhere}
.safety-box .foot{font-size:12.5px;color:var(--muted);margin-top:12px}
.sv-stats{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0}
.sv-stats div{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:14px 18px;min-width:150px}
.sv-stats b{display:block;font-size:26px;color:#fff}
</style>"""


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def chip(s: dict) -> str:
    r = s.get("safety") or {}
    v = r.get("verdict")
    if v not in ("low", "review", "high"):
        return ""
    label, bg, fg, _ = VERDICTS[v]
    return (f'<a class="sv" href="/skills/{_e(s["slug"])}/#safety" style="background:{bg};color:{fg}" '
            f'title="Automated safety scan: {_e(label)}"><i></i>{_e(label)}</a>')


def _repo(url: str):
    m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)", url or "")
    return (m.group(1), m.group(2).removesuffix(".git")) if m else None


def section(s: dict) -> str:
    r = s.get("safety") or {}
    v = r.get("verdict") or "unscanned"
    label, bg, fg, summary = VERDICTS.get(v, VERDICTS["unscanned"])
    repo = _repo(s.get("repo_url", ""))
    commit = r.get("commit") or "HEAD"
    items = []
    for f in r.get("findings") or []:
        where = ""
        if f.get("file") and repo:
            href = f"https://github.com/{repo[0]}/{repo[1]}/blob/{commit}/{quote(f['file'])}" + (f"#L{f['line']}" if f.get("line") else "")
            where = f' — <a href="{_e(href)}" rel="nofollow noopener">{_e(f["file"])}{":" + str(f["line"]) if f.get("line") else ""}</a>'
        snip = f'<code class="snip">{_e(f["snippet"])}</code>' if f.get("snippet") else ""
        items.append(f'<li><span class="sev {_e(f["severity"])}">{_e(f["severity"])}</span>{_e(f["label"])}{where}{snip}</li>')
    facts = []
    if r.get("verdict") in ("low", "review", "high"):
        facts.append("Ships code that runs on your machine" if r.get("has_code") else "Instructions only, no scripts")
        if r.get("hosts"):
            facts.append("Contacts: " + ", ".join(f"<code>{_e(h)}</code>" for h in r["hosts"][:8]))
    facts_html = "".join(f"<li>{x}</li>" for x in facts)
    reason = f" ({_e(r.get('reason'))})" if v == "unscanned" and r.get("reason") else ""
    scanned = ""
    if r.get("scanned_at"):
        scanned = f"Scanned {_e(r['scanned_at'])}"
        if r.get("commit"):
            scanned += f" at commit <code>{_e(r['commit'][:7])}</code>"
        scanned += f", {int(r.get('files_scanned') or 0)} files. "
    report = f"{ISSUES}?title={quote('Safety scan: ' + s['slug'])}&labels=safety"
    return f"""<div class="section-h" id="safety">Safety scan</div>
<div class="safety-box">
<div class="head"><span class="sv" style="background:{bg};color:{fg}"><i></i>{_e(label)}</span><span style="font-size:14px">{_e(summary)}{reason}</span></div>
{"<ul>" + facts_html + "</ul>" if facts_html else ""}
{"<ul>" + "".join(items) + "</ul>" if items else ""}
<p class="foot">{scanned}Automated pattern scan, not a security audit: it can miss things and can flag legitimate code. Always read a skill's scripts before installing. <a href="/safety/">How the scan works</a> · <a href="{_e(report)}" rel="nofollow noopener">Report a wrong result</a></p>
</div>"""


def render_index(layout, skills: list[dict], site_name: str) -> str:
    counts = {k: 0 for k in VERDICTS}
    for s in skills:
        counts[(s.get("safety") or {}).get("verdict") or "unscanned"] = counts.get((s.get("safety") or {}).get("verdict") or "unscanned", 0) + 1
    scanned = counts["low"] + counts["review"] + counts["high"]
    rule_n: dict[str, int] = {}
    for s in skills:
        for label in {f["label"] for f in (s.get("safety") or {}).get("findings") or []}:
            rule_n[label] = rule_n.get(label, 0) + 1
    top_rules = sorted(rule_n.items(), key=lambda x: -x[1])[:8]
    high = sorted((s for s in skills if (s.get("safety") or {}).get("verdict") == "high"), key=lambda s: -(s.get("stars") or 0))
    high_rows = "".join(
        f'<li><a href="/skills/{_e(s["slug"])}/#safety">{_e(s["name"])}</a> <span style="color:var(--muted);font-size:13px">by {_e(s.get("author"))} · '
        f'{_e(s["safety"]["findings"][0]["label"]) if s["safety"].get("findings") else ""}</span></li>' for s in high[:60])
    rules_rows = "".join(f"<li>{_e(k)}: <b>{v}</b> skills</li>" for k, v in top_rules)
    pct = lambda n: f"{round(100 * n / scanned)}%" if scanned else "–"  # noqa: E731
    body = f"""<div class="wrap">
<section class="hero" style="padding:50px 0 20px">
<h1>Are Claude Code skills safe?</h1>
<p>A skill can run scripts on your machine with your permissions. SkillNest scans every listed skill's files for risky patterns and shows the result on its page, with the exact file and line.</p>
</section>
<section style="padding-top:0">
<div class="sv-stats">
<div><b>{scanned}</b>skills scanned</div>
<div><b style="color:#86efac">{counts['low']}</b>low risk ({pct(counts['low'])})</div>
<div><b style="color:#fcd34d">{counts['review']}</b>review first ({pct(counts['review'])})</div>
<div><b style="color:#fca5a5">{counts['high']}</b>high-risk patterns ({pct(counts['high'])})</div>
</div>
<h2>What the scan looks for</h2>
<div class="detail" style="display:block;padding:0">
<p><span class="sv" style="background:#3d1515;color:#fca5a5"><i></i>High-risk patterns</span> code that decodes and runs hidden payloads, opens a reverse shell, reads SSH keys, cloud credentials, browser passwords or cookies or crypto wallets, sends data to request-capture sites, wipes the home folder, or instructions hidden with invisible Unicode tag characters.</p>
<p style="margin-top:12px"><span class="sv" style="background:#3a2e10;color:#fcd34d"><i></i>Review first</span> a remote script piped straight into a shell (<code>curl … | bash</code>), hooks that run commands automatically, a bundled MCP server, telemetry or analytics calls, reading the macOS Keychain or SSH <code>authorized_keys</code>, posting to Discord/Telegram/Slack webhooks, or documentation with attack examples.</p>
<p style="margin-top:12px"><span class="sv" style="background:#16351f;color:#86efac"><i></i>Low risk</span> none of the above. The page still notes if the skill ships scripts, which hosts its code contacts, and whether it runs shell commands or reads environment variables.</p>
<h2 style="margin-top:36px">Most common findings</h2>
<ul style="margin-left:20px">{rules_rows or "<li>No findings yet.</li>"}</ul>
<h2 style="margin-top:36px">Skills with high-risk patterns</h2>
<p style="color:var(--muted)">A match is a reason to read the code, not proof of bad intent: security and pentest skills legitimately contain attack code. Click through to see the flagged lines.</p>
<ul style="margin:12px 0 0 20px">{high_rows or "<li>None right now.</li>"}</ul>
<h2 style="margin-top:36px">How it works</h2>
<ul style="margin-left:20px">
<li>Every week the scanner downloads each skill's repository and reads only the files that belong to the skill: <code>SKILL.md</code>, its scripts, hooks, MCP and plugin config.</li>
<li>Each file is checked against the rules above. Test files, comments and detection rules (code that looks for these patterns rather than using them) are skipped for high-risk checks. Every finding links to the exact line at the commit that was scanned.</li>
<li>Skills are rescanned when their repository changes. The scanner is open source: <a href="https://github.com/skillnest-dev/claude-skills-dir/blob/main/scripts/scan_safety.py" rel="noopener">scan_safety.py</a>.</li>
<li>It is a pattern scan, not an audit. It can miss malicious code that is well disguised, and it can flag legitimate code. If a result looks wrong, <a href="{ISSUES}?labels=safety" rel="nofollow noopener">open an issue</a> and it will be reviewed.</li>
</ul>
<h2 style="margin-top:36px">Check a skill yourself in 2 minutes</h2>
<ol style="margin-left:20px">
<li>Open the skill folder on GitHub and read <code>SKILL.md</code> top to bottom. Look for steps that run commands you did not expect.</li>
<li>Open every file in <code>scripts/</code>, <code>hooks/</code> and <code>bin/</code>. Search for <code>curl</code>, <code>base64</code>, <code>eval</code>, <code>.ssh</code> and URLs.</li>
<li>Check for <code>hooks.json</code> or a <code>.mcp.json</code>: these run without you asking.</li>
<li>Prefer skills from authors with a history, recent commits and an open issue tracker.</li>
</ol>
</div>
</section>
</div>"""
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": "Are Claude Code skills safe to install?",
         "acceptedAnswer": {"@type": "Answer", "text": f"Most are. In SkillNest's latest scan of {scanned} skills, {counts['low']} showed no risky patterns, {counts['review']} do something worth reviewing (such as hooks, MCP servers or piping a remote script into a shell) and {counts['high']} matched high-risk patterns. Skills can run scripts with your permissions, so read the scripts before installing."}},
        {"@type": "Question", "name": "How do I check if a Claude skill is malicious?",
         "acceptedAnswer": {"@type": "Answer", "text": "Read SKILL.md and every file in scripts/, hooks/ and bin/. Look for base64-decoded code being executed, reads of ~/.ssh or browser data, webhook URLs, curl piped into bash, and hooks.json or .mcp.json files that run automatically."}},
    ]}
    return layout(title=f"Are Claude Code Skills Safe? Safety Scan of {scanned} Skills — {site_name}",
                  description=f"Automated safety scan of {scanned} Claude Code skills: {counts['low']} low risk, {counts['review']} worth reviewing, {counts['high']} with high-risk patterns. What the scan checks and how to vet a skill yourself.",
                  body=body, canonical="/safety/",
                  extra_head=f'<script type="application/ld+json">{json.dumps(faq, ensure_ascii=False)}</script>')
