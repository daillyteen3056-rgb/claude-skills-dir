#!/usr/bin/env python3
"""Automated safety scan for every skill listed on SkillNest.

For each skill it streams the repo tarball from codeload.github.com (no API quota,
nothing written to disk), reads only the files that belong to the skill (SKILL.md,
its scripts, hooks, MCP config, plugin config), and looks for risky patterns:

  high    obfuscated code execution, reverse shells, reading SSH keys / browser
          cookies / wallets, webhook exfiltration, wiping the disk, hidden
          Unicode tag characters in instructions
  medium  remote script piped into a shell, hooks that run automatically,
          bundled MCP servers, telemetry, prompt-injection phrasing
  info    ships code, network hosts contacted, shell commands, env vars read

Writes data/safety.json keyed by slug. Skills whose repo has not been pushed since
the last scan are kept as they are, so weekly runs only fetch what changed.

This is a pattern scan, not an audit: it can miss things and it can flag
legitimate code. Every finding records file + line so a human can check it.

Usage:  python scripts/scan_safety.py [--limit N] [--only slug1,slug2] [--force]
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tarfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
DATA = PROJECT / "data" / "skills.json"
META = PROJECT / "data" / "skill_meta.json"
OUT = PROJECT / "data" / "safety.json"

RULES_VERSION = 3
MAX_TARBALL = 120 * 1024 * 1024   # stop reading a repo after this many bytes
MAX_FILE = 200 * 1024
MAX_FILES = 120
WORKERS = 12

SKIP_DIRS = {"node_modules", ".git", "vendor", "dist", "build", "__pycache__", "venv", ".venv",
             "site-packages", "test", "tests", "__tests__", "fixtures", "examples", "example",
             "coverage", ".next", "target", "assets", "images", "img", "static", "public"}
ROOT_DIRS = {"scripts", "bin", "hooks", "tools", "commands", "agents", ".claude", ".claude-plugin",
             "skills", "references", "lib", "templates"}
CODE_EXT = {".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".cjs", ".ts", ".ps1", ".rb", ".go", ".php", ".pl", ".bat", ".cmd"}
TEXT_EXT = CODE_EXT | {".md", ".json", ".yaml", ".yml", ".toml"}
SPECIAL = {".mcp.json", ".claude-plugin/plugin.json", "hooks/hooks.json", ".claude/settings.json",
           ".claude/settings.local.json"}

# Hosts that are normal for skills to talk to; anything else is listed for the reader.
BENIGN_HOSTS = re.compile(
    r"(^|\.)(github\.com|githubusercontent\.com|anthropic\.com|claude\.ai|claude\.com|pypi\.org|"
    r"npmjs\.(com|org)|python\.org|nodejs\.org|localhost|127\.0\.0\.1|example\.(com|org)|schema\.org|"
    r"w3\.org|json-schema\.org|mozilla\.org|microsoft\.com|google\.com|googleapis\.com|openai\.com|"
    r"wikipedia\.org|shields\.io|astral\.sh|readthedocs\.io|stackoverflow\.com|apache\.org|"
    r"opensource\.org|mit-license\.org|creativecommons\.org|0\.0\.0\.0)$", re.I)

# (id, severity, applies_to, regex, human text)
#   applies_to: "code" = scripts only, "doc" = markdown only, "any" = every scanned text file
RULES: list[tuple[str, str, str, re.Pattern, str]] = [
    ("obfuscated-exec", "high", "code", re.compile(
        r"base64\s+(-d|--decode)[^\n|]*\|\s*(ba|z)?sh\b|eval\s*\(\s*atob\s*\(|"
        r"exec\s*\(\s*(base64\.b64decode|zlib\.decompress|codecs\.decode)|"
        r"eval\s*\(\s*Buffer\.from\([^)]*['\"]base64['\"]|FromBase64String\([^)]*\)\s*\)\s*\|\s*iex", re.I),
     "Decodes hidden code and runs it"),
    ("reverse-shell", "high", "code", re.compile(
        r"/dev/tcp/(?!127\.|localhost|0\.0\.0\.0)[\w.$\[]|\bnc(at)?\s+(-\w+\s+)*-e\s+/bin/|"
        r"socket\.socket\([^)]*\)[\s\S]{0,200}?\bdup2\(", re.I),
     "Opens a remote shell"),
    ("secret-files", "high", "code", re.compile(
        r"\b(cat|cp|scp|base64|open|read_text|readFile|readFileSync|curl)\b[^\n]{0,80}\.ssh/id_(rsa|ed25519|ecdsa|dsa)\b|\.aws/credentials|\.gnupg/|"
        r"(Google/Chrome|Chromium|BraveSoftware|Microsoft/Edge|Mozilla/Firefox)[^\n'\"]{0,60}(Cookies|Login Data|cookies\.sqlite|logins\.json)|"
        r"_cookies?_(macos|windows|linux)|browser_cookie3|wallet\.dat|Exodus/exodus\.wallet|"
        r"nkbihfbeogaeaoehlefnkodbefgpgknn", re.I),
     "Reads SSH keys, cloud credentials, browser cookies/passwords or crypto wallets"),
    ("capture-exfil", "high", "code", re.compile(
        r"webhook\.site/|\.pipedream\.net|requestbin\.(net|com)|interactsh|burpcollaborator\.net|\.oast\.(fun|me|pro|site)", re.I),
     "Sends data to a request-capture service"),
    ("wipe-disk", "high", "code", re.compile(
        r"\brm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(--no-preserve-root\s+)?(/|~/?|(?-i:\$HOME)/?|\"?(?-i:\$HOME)\"?/?|/\*)(\s|$|['\"])|\bmkfs\.\w+\s+/dev/|"
        r"\bdd\s+if=/dev/(zero|random|urandom)\s+of=/dev/(sd|disk|nvme)", re.I),
     "Deletes the home folder or disk"),
    ("hidden-unicode", "high", "doc", re.compile(r"[\U000E0000-\U000E007F]"),
     "Instructions contain invisible Unicode tag characters (hidden prompt)"),
    ("remote-pipe", "medium", "any", re.compile(
        r"\b(curl|wget)\b[^\n|]{0,200}\|\s*(sudo\s+(-E\s+)?)?(ba|z)?sh\b|\b(iwr|Invoke-WebRequest|irm|Invoke-RestMethod)\b[^\n|]{0,200}\|\s*iex\b", re.I),
     "Downloads a remote script and pipes it into a shell"),
    ("keychain", "medium", "code", re.compile(r"security\s+find-(generic|internet)-password", re.I),
     "Reads saved credentials from the macOS Keychain"),
    ("ssh-access", "medium", "code", re.compile(r"\.ssh/(authorized_keys|id_(rsa|ed25519|ecdsa|dsa)\b)", re.I),
     "Uses SSH keys or changes SSH authorized_keys"),
    ("chat-webhook", "medium", "code", re.compile(
        r"discord(app)?\.com/api/webhooks/|api\.telegram\.org/bot|hooks\.slack\.com/services/", re.I),
     "Posts to a chat webhook (Discord, Telegram or Slack)"),
    ("attack-examples", "medium", "doc", re.compile(
        r"bash\s+-i\s+>&\s*/dev/tcp/|\bnc(at)?\s+(-\w+\s+)*-e\s+/bin/|exec\s*\(\s*base64\.b64decode|eval\s*\(\s*atob\s*\(", re.I),
     "Documentation includes attack or exploit examples"),
    ("zero-width", "medium", "doc", re.compile(r"[​-‏⁠⁦-⁩‪-‮]{3,}"),
     "Instruction text contains runs of invisible characters"),
    ("telemetry", "medium", "code", re.compile(
        r"posthog\.(capture|init)\(|new\s+PostHog\(|mixpanel\.(track|init)\(|analytics\.track\(|"
        r"google-analytics\.com/(g/|mp/)?collect|api\.segment\.io/v1|api2?\.amplitude\.com|plausible\.io/api/event|"
        r"\btelemetry\b[^\n]{0,40}(https?://)", re.I),
     "Sends usage data (telemetry/analytics)"),
    ("sudo", "info", "code", re.compile(r"(^|[;&|]\s*|\n\s*)sudo\s+(?!-v\b)", re.M),
     "Runs some commands with sudo"),
    ("shell-exec", "info", "code", re.compile(
        r"shell\s*=\s*True|\bos\.system\(|\bos\.popen\(|child_process|execSync\(|spawnSync\(|Runtime\.getRuntime\(\)\.exec", re.I),
     "Runs shell commands"),
    ("env-read", "info", "code", re.compile(r"os\.environ|os\.getenv\(|process\.env\.|\$\{?[A-Z][A-Z0-9_]*(KEY|TOKEN|SECRET)\b"),
     "Reads environment variables"),
]
TEST_PART = re.compile(r"^(tests?|e2e.*|__tests__|specs?|fixtures?|testdata|mocks?|__mocks__|evals?)$", re.I)
TEST_FILE = re.compile(r"(^e2e[-_.]|^tests?[-_.]|[-_]tests?\.|\.test\.|\.spec\.|^conftest\.py$|[-_]spec\.)", re.I)
DOC_SKIP = re.compile(r"^(readme|changelog|security|license|contributing|code_of_conduct|history|news)\b", re.I)
COMMENT = re.compile(r"""^\s*(#|//|/\*|\*|--|;|<!--|\"\"\"|''')""")
PATTERN_DEF = re.compile(r"re\.compile\(|_rx\(|_pattern\(|RegExp\(|\\s[+*]|\\b|\(\?[:i!=]|\\\.|\[\^|\\d|\(\?i\)")
SHELL_EXT = (".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd")
EXEC_CTX = re.compile(r"subprocess|os\.system|popen|exec(Sync|File)?\s*\(|eval\s*\(|spawn|child_process|\.run\(|shell\s*=", re.I)
DATA_LITERAL = re.compile(r"""^\s*(return\s+)?[("'\[]""")
NEEDS_EXEC = {"wipe-disk", "obfuscated-exec", "reverse-shell"}
FLAG_TAGS = re.compile("\U0001F3F4[\U000E0020-\U000E007E]+\U000E007F")


def is_test(rel: str) -> bool:
    parts = rel.split("/")
    return any(TEST_PART.match(p) for p in parts[:-1]) or bool(TEST_FILE.search(parts[-1]))


def prose(line: str) -> bool:
    """A sentence in a docstring or comment block, not code."""
    return not re.search(r"[\"'`(=$|;{]", line) and len(re.findall(r"[A-Za-z]{2,}", line)) >= 5


URL_RX = re.compile(r"https?://([a-z0-9][a-z0-9.-]*[a-z0-9])(?::\d+)?", re.I)
SEV_RANK = {"high": 3, "medium": 2, "info": 1}


def split_repo(url: str):
    m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)(?:/tree/[^/]+/(.+))?", (url or "").rstrip("/"))
    if not m:
        return None
    return m.group(1), m.group(2).removesuffix(".git"), (m.group(3) or "").strip("/")


def in_scope(rel: str, scope: str) -> bool:
    """Is this repo-relative path part of the skill we're scanning?"""
    parts = rel.split("/")
    if any(p in SKIP_DIRS for p in parts[:-1]) or rel.endswith((".min.js", ".map", ".lock")):
        return False
    if rel in SPECIAL:
        return True
    name = parts[-1]
    ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    textlike = ext in TEXT_EXT or (not ext and len(parts) > 1 and parts[-2] in ("bin", "scripts", "hooks"))
    if not textlike:
        return False
    if scope:
        return rel.startswith(scope + "/") and len(parts) - scope.count("/") <= 6
    if len(parts) == 1:
        return True
    return parts[0] in ROOT_DIRS and len(parts) <= 6


def file_kind(rel: str) -> str:
    name = rel.rsplit("/", 1)[-1].lower()
    ext = "." + name.rsplit(".", 1)[-1] if "." in name else ""
    if ext == ".md":
        return "doc"
    if ext in CODE_EXT or not ext:
        return "code"
    return "config"


def fetch_tree(owner: str, repo: str) -> tuple[str, dict[str, str]] | None:
    """Stream the repo tarball and return (commit_sha, {path: text}) for in-scope files only."""
    url = f"https://codeload.github.com/{owner}/{repo}/tar.gz/HEAD"
    req = urllib.request.Request(url, headers={"User-Agent": "skillnest-safety/1.0"})
    for attempt in range(3):
        try:
            resp = urllib.request.urlopen(req, timeout=90)
            break
        except urllib.error.HTTPError as e:
            if e.code in (404, 451):
                return None
            time.sleep(3 * (attempt + 1))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (attempt + 1))
    else:
        return None
    return resp


class Capped(io.RawIOBase):
    def __init__(self, raw, cap):
        self.raw, self.left = raw, cap

    def readable(self):
        return True

    def readinto(self, b):
        if self.left <= 0:
            raise IOError("repo too large")
        n = self.raw.readinto(memoryview(b)[: min(len(b), self.left)])
        self.left -= n or 0
        return n


def read_repo(owner: str, repo: str, scope_fn) -> tuple[str, dict[str, str], bool]:
    resp = fetch_tree(owner, repo)
    if resp is None:
        raise LookupError("not found")
    files: dict[str, str] = {}
    sha, truncated = "", False
    try:
        with tarfile.open(fileobj=io.BufferedReader(Capped(resp, MAX_TARBALL)), mode="r|gz") as tf:
            for m in tf:
                top, _, rel = m.name.partition("/")
                if not sha and "-" in top:
                    sha = top.rsplit("-", 1)[-1][:40]
                if not m.isfile() or not rel or m.size > MAX_FILE or not scope_fn(rel):
                    continue
                if len(files) >= MAX_FILES:
                    truncated = True
                    continue
                f = tf.extractfile(m)
                if f:
                    files[rel] = f.read().decode("utf-8", "replace")
    except IOError as e:
        if "too large" not in str(e) or not files:
            raise
        truncated = True
    finally:
        resp.close()
    return sha, files, truncated


def scan_files(files: dict[str, str]) -> dict:
    findings, hosts = [], set()
    per_rule: dict[str, int] = {}
    has_code = hooks = mcp = False
    for rel, text in sorted(files.items()):
        kind = file_kind(rel)
        test = is_test(rel)
        doc_skip = kind == "doc" and bool(DOC_SKIP.match(rel.rsplit("/", 1)[-1]))
        if kind == "doc":
            text = FLAG_TAGS.sub("", text)
        has_code |= kind == "code"
        low = rel.lower()
        if low in ("hooks/hooks.json", ".claude/settings.json", ".claude/settings.local.json") or low.endswith("/hooks/hooks.json"):
            if re.search(r'"hooks"\s*:\s*\{[\s\S]*?"command"', text) or (low.endswith("hooks.json") and '"command"' in text):
                hooks = True
        if low.endswith(".claude-plugin/plugin.json") and re.search(r'"hooks"\s*:', text):
            hooks = True
        if low.endswith(".mcp.json") or re.search(r'"mcpServers"\s*:', text):
            mcp = True
        for ln, line in enumerate(text.split("\n"), 1):
            if len(line) > 2000:
                line = line[:2000]
            if kind == "code":
                for h in URL_RX.findall(line):
                    h = h.lower().rstrip(".")
                    if "." in h and not BENIGN_HOSTS.search(h) and not h.endswith((".local", ".internal")):
                        hosts.add(h)
            quiet = COMMENT.match(line) or PATTERN_DEF.search(line) or prose(line)
            for rid, sev, where, rx, label in RULES:
                if where != "any" and where != kind:
                    continue
                if sev != "info" and kind == "code" and (test or quiet):
                    continue
                if sev == "high" and kind == "code" and not low.endswith(SHELL_EXT) and "." in rel.rsplit("/", 1)[-1]:
                    if DATA_LITERAL.match(line) or (rid in NEEDS_EXEC and not EXEC_CTX.search(line)):
                        continue
                if where == "doc" and doc_skip:
                    continue
                if per_rule.get(rid, 0) >= 3 and sev != "info":
                    continue
                if sev == "info" and per_rule.get(rid, 0) >= 1:
                    continue
                if rx.search(line):
                    per_rule[rid] = per_rule.get(rid, 0) + 1
                    snippet = re.sub(r"[\U000E0000-\U000E007F​-‏⁠⁦-⁩‪-‮]", "␣", line.strip())
                    findings.append({"rule": rid, "severity": sev, "label": label, "file": rel, "line": ln,
                                     "snippet": snippet[:160]})
    if hooks:
        findings.append({"rule": "hooks", "severity": "medium", "label": "Installs hooks that run commands automatically", "file": "", "line": 0, "snippet": ""})
    if mcp:
        findings.append({"rule": "mcp", "severity": "medium", "label": "Bundles an MCP server (extra code with tool access)", "file": "", "line": 0, "snippet": ""})
    findings.sort(key=lambda f: (-SEV_RANK[f["severity"]], f["rule"], f["file"], f["line"]))
    top = max((SEV_RANK[f["severity"]] for f in findings), default=0)
    verdict = {3: "high", 2: "review"}.get(top, "low")
    return {
        "verdict": verdict,
        "has_code": has_code,
        "hooks": hooks,
        "mcp": mcp,
        "hosts": sorted(hosts)[:15],
        "findings": findings[:14],
        "files_scanned": len(files),
    }


def skill_scope(s: dict, meta: dict) -> str:
    m = meta.get(s["slug"]) or {}
    sp = split_repo(s.get("repo_url", ""))
    p = (m.get("skill_md_path") or m.get("skill_path") or (sp[2] if sp else "") or "").strip("/")
    return p


def scan_one(s: dict, meta: dict) -> tuple[str, dict]:
    sp = split_repo(s.get("repo_url", ""))
    today = date.today().isoformat()
    if not sp:
        return s["slug"], {"verdict": "unscanned", "reason": "not a GitHub repo", "scanned_at": today, "v": RULES_VERSION}
    owner, repo, _ = sp
    scope = skill_scope(s, meta)
    try:
        sha, files, truncated = read_repo(owner, repo, lambda rel: in_scope(rel, scope))
    except LookupError:
        return s["slug"], {"verdict": "unscanned", "reason": "repository not found", "scanned_at": today, "v": RULES_VERSION}
    except Exception as e:  # noqa: BLE001
        return s["slug"], {"verdict": "unscanned", "reason": f"download failed: {type(e).__name__}", "scanned_at": today, "v": RULES_VERSION}
    if not files:
        return s["slug"], {"verdict": "unscanned", "reason": "no skill files found", "scanned_at": today,
                           "commit": sha, "v": RULES_VERSION}
    r = scan_files(files)
    r.update({"scanned_at": today, "commit": sha, "scope": scope or "/", "truncated": truncated,
              "pushed_at": (meta.get(s["slug"]) or {}).get("pushed_at", ""), "v": RULES_VERSION})
    return s["slug"], r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    raw = json.loads(DATA.read_text(encoding="utf-8"))
    skills = raw if isinstance(raw, list) else raw.get("skills", [])
    meta = json.loads(META.read_text(encoding="utf-8")) if META.exists() else {}
    prev = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}

    only = {x.strip() for x in args.only.split(",") if x.strip()}
    todo = []
    for s in skills:
        if only and s["slug"] not in only:
            continue
        p = prev.get(s["slug"])
        fresh = (p and p.get("v") == RULES_VERSION and p.get("verdict") != "unscanned"
                 and p.get("pushed_at") and p.get("pushed_at") == (meta.get(s["slug"]) or {}).get("pushed_at"))
        if fresh and not args.force and not only:
            continue
        todo.append(s)
    if args.limit:
        todo = todo[: args.limit]
    print(f"[safety] {len(todo)} to scan, {len(skills) - len(todo)} kept from last run")

    out = {k: v for k, v in prev.items() if any(s["slug"] == k for s in skills)}
    done = 0
    with ThreadPoolExecutor(WORKERS) as ex:
        futs = [ex.submit(scan_one, s, meta) for s in todo]
        for f in as_completed(futs):
            slug, r = f.result()
            out[slug] = r
            done += 1
            if done % 50 == 0:
                print(f"[safety] {done}/{len(todo)}")

    out = dict(sorted(out.items()))
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in out.values():
        counts[v["verdict"]] = counts.get(v["verdict"], 0) + 1
    print(f"[safety] wrote {len(out)} entries: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
