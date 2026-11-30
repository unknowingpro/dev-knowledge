#!/usr/bin/env python3
"""kb.py — keep the dev-knowledge base honest.

Python 3.8+, standard library only.

Commands
  index              rebuild INDEX.md from entries/
  index --check      report only, exit 1 when INDEX.md is out of date
  lint               schema, links, secrets, denylist, confidentiality (exit 1 on errors)
  study PATH         read a project folder and print one page about its real shape
  deps PATH          list the libraries a project declares, from its manifests
  status             one screen on the health of the base
  brief STACK...     what the KB already knows that fits a stack you are starting
  link SLUG [ID...]  attach a project to entries, creating its profile if needed
  search WORDS...    rank entries by keyword
  stale              list entries due for re-verification
  export             write the whole base as one deterministic markdown file
  onboard PATH       study + deps + brief for an unfamiliar project, one report
  refresh SLUG PATH  git-based drift report: is a project profile stale?
  capture ID         write a draft entry to pending/ (auto-learning Level A/B)
  pending            list drafts waiting in pending/
  promote ID         publish a draft to entries/ (or --discard to drop it)

KB location: --kb PATH, else $DEV_KNOWLEDGE_HOME, else ~/Documents/dev-knowledge
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import os
import re
import sys
from pathlib import Path

KB_ENV = "DEV_KNOWLEDGE_HOME"
DEFAULT_KB = "~/Documents/dev-knowledge"

BEGIN = "<!-- BEGIN INDEX -->"
END = "<!-- END INDEX -->"

TYPES = {
    "library": ("What it's for", "Why chosen", "Gotchas", "When not to use"),
    "solution": ("Problem", "Solution", "Gotchas"),
    "pitfall": ("Symptom", "Root cause", "Fix", "How to spot it early"),
    "decision": ("Context", "Decision", "Tradeoffs", "Revisit when"),
    "pattern": ("When to use", "Structure", "Anti-patterns", "When not to use"),
    "tool": ("What it's for", "Usage", "Gotchas", "When not to use"),
    "deadend": ("What was tried", "Why it looked right", "Why it failed", "What to do instead"),
}
DOMAINS = (
    "ui", "frontend", "backend", "data", "infra", "security", "design", "api",
    "testing", "tooling", "workflow",
)
CONFIDENCE = ("verified", "tested-once", "unverified")
STATUSES = ("active", "deprecated", "superseded")
ORIGINS = ("open", "confidential")

REQUIRED_ENTRY = (
    "id",
    "type",
    "title",
    "domain",
    "tags",
    "stack",
    "verified_on",
    "confidence",
    "status",
    "origin",
    "projects",
)
REQUIRED_PROJECT = ("slug", "origin", "stack", "updated")

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
OPAQUE_RE = re.compile(r"^proj-[a-z0-9]+$")
LINK_RE = re.compile(r"\[\[([^\[\]\s]+)\]\]")
HEADING_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)
FENCE_RE = re.compile(r"^```[^\n]*\n(.*?)^```", re.MULTILINE | re.DOTALL)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
INTERNAL_HOST_RE = re.compile(
    r"(\.(?:local|internal|corp|lan|intranet|home)\b)"
    r"|(?<!\d)(?:10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+)(?!\d)"
)
OK_IPS = {
    "127.0.0.1",
    "0.0.0.0",
    "255.255.255.255",
    "1.1.1.1",
    "8.8.8.8",
    "10.0.2.2",  # Android emulator alias for the host loopback
}
PLACEHOLDER_WORDS = ("example", "changeme", "your", "xxxx", "****", "placeholder", "redacted", "...")

SECRET_PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("Stripe secret key", re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    ("API secret key (sk-...)", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("credentials inside URL", re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://[^/\s:@]+:[^/\s:@]+@[^\s/]+")),
    ("Bearer token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{20,}")),
    (
        "assigned secret",
        re.compile(
            r"(?i)\b(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token"
            r"|client[_-]?secret)\b\s*[:=]\s*[\"']?[^\s\"'<>{}$]{8,}"
        ),
    ),
]


# --------------------------------------------------------------------- helpers


def resolve_kb(explicit):
    if explicit:
        return Path(explicit).expanduser().resolve()
    from_env = os.environ.get(KB_ENV)
    if from_env:
        return Path(from_env).expanduser().resolve()
    return Path(DEFAULT_KB).expanduser().resolve()


def _short(path):
    shown = str(path)
    home = str(Path.home())
    return "~" + shown[len(home):] if shown.startswith(home) else shown


def as_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value] if value else []


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_value(raw):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        body = raw[1:-1].strip()
        if not body:
            return []
        return [unquote(part) for part in body.split(",") if part.strip()]
    return unquote(raw)


def split_front_matter(text):
    """Return (meta, body, error)."""
    match = re.match(r"\A---\r?\n(.*?)\r?\n---[ \t]*\r?\n?", text, re.DOTALL)
    if not match:
        return {}, text, "no YAML front matter at the top of the file"
    meta = {}
    for line in match.group(1).splitlines():
        line = line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            return {}, text, "front matter line without a key: %s" % line.strip()
        key, _, raw = line.partition(":")
        meta[key.strip()] = parse_value(raw)
    return meta, text[match.end():], None


def normalize_heading(text):
    return re.sub(r"\s+", " ", text.strip().rstrip(":").lower())


def parse_date(value):
    try:
        return datetime.date.fromisoformat(str(value).strip())
    except (ValueError, TypeError):
        return None


def line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def line_at(text, offset):
    start = text.rfind("\n", 0, offset) + 1
    end = text.find("\n", offset)
    if end < 0:
        end = len(text)
    return text[start:end].strip()


# --------------------------------------------------------------------- loading


def load_entries(kb):
    entries, errors = [], []
    root = kb / "entries"
    if not root.is_dir():
        return entries, [(root, 1, "no entries/ folder in %s" % kb)]
    for path in sorted(root.glob("*.md")):
        if path.name.startswith("_") or path.name.startswith("."):
            continue
        text = path.read_text(encoding="utf-8")
        meta, body, error = split_front_matter(text)
        if error:
            errors.append((path, 1, error))
            continue
        entries.append((path, meta, body, text))
    return entries, errors


def load_projects(kb):
    projects, errors = {}, []
    root = kb / "projects"
    if not root.is_dir():
        return projects, [(root, 1, "no projects/ folder in %s" % kb)]
    for path in sorted(root.glob("*.md")):
        if path.name.startswith("_") or path.name.startswith("."):
            continue
        text = path.read_text(encoding="utf-8")
        meta, body, error = split_front_matter(text)
        if error:
            errors.append((path, 1, error))
            continue
        projects[path.stem] = (path, meta, body, text)
    return projects, errors


def load_recommendations(kb):
    found, errors = {}, []
    root = kb / "recommendations"
    if not root.is_dir():
        return found, [(root, 1, "no recommendations/ folder in %s" % kb)]
    for path in sorted(root.glob("*.md")):
        if path.name.startswith("_") or path.name.startswith("."):
            continue
        text = path.read_text(encoding="utf-8")
        meta, body, error = split_front_matter(text)
        if error:
            errors.append((path, 1, error))
            continue
        found[path.stem] = (path, meta, body, text)
    return found, errors


def load_denylist(kb):
    path = kb / "denylist.txt"
    if not path.is_file():
        return []
    terms = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        terms.append(line.lower())
    return terms


# --------------------------------------------------------------------- checks


class Report:
    def __init__(self):
        self.rows = []

    def error(self, path, line, message):
        self.rows.append(("error", path, line, message))

    def warn(self, path, line, message):
        self.rows.append(("warn", path, line, message))

    @property
    def errors(self):
        return [row for row in self.rows if row[0] == "error"]

    def emit(self, kb, stream=sys.stdout):
        order = {"error": 0, "warn": 1}
        for level, path, line, message in sorted(
            self.rows, key=lambda row: (order[row[0]], str(row[1]), row[2])
        ):
            try:
                shown = str(Path(path).relative_to(kb))
            except ValueError:
                shown = str(path)
            stream.write("%s:%s  %-5s  %s\n" % (shown, line, level, message))


def scan_text(text, path, report, denylist, confidential, origin_known):
    for name, pattern in SECRET_PATTERNS:
        for match in pattern.finditer(text):
            found = match.group(0)
            if any(word in found.lower() for word in PLACEHOLDER_WORDS):
                continue
            report.error(path, line_of(text, match.start()), "possible %s: %s" % (name, found.strip()[:70]))

    for match in EMAIL_RE.finditer(text):
        level = "error" if confidential else "warn"
        getattr(report, level)(
            path, line_of(text, match.start()), "email address: %s" % match.group(0)
        )

    for match in IPV4_RE.finditer(text):
        found = match.group(0)
        if found in OK_IPS:
            continue
        level = "error" if confidential else "warn"
        getattr(report, level)(path, line_of(text, match.start()), "IP address: %s" % found)

    if confidential:
        for match in INTERNAL_HOST_RE.finditer(text):
            report.error(
                path, line_of(text, match.start()), "internal host: %s" % match.group(0)
            )

    if denylist and origin_known:
        lowered = text.lower()
        for term in denylist:
            start = 0
            while True:
                index = lowered.find(term, start)
                if index < 0:
                    break
                report.error(
                    path, line_of(text, index), "denylisted term %r" % term
                )
                start = index + len(term)


def check_entry(path, meta, body, text, projects, denylist, report, ids):
    if path.stem != meta.get("id"):
        report.error(path, 1, "file name does not match id %r" % meta.get("id", ""))

    for key in REQUIRED_ENTRY:
        if not meta.get(key):
            report.error(path, 1, "missing required field %r" % key)

    entry_id = meta.get("id", "")
    if entry_id and not ID_RE.match(str(entry_id)):
        report.error(path, 1, "id is not kebab-case: %r" % entry_id)

    entry_type = meta.get("type")
    if entry_type and entry_type not in TYPES:
        report.error(
            path, 1, "unknown type %r (valid: %s)" % (entry_type, ", ".join(sorted(TYPES)))
        )

    domain = meta.get("domain")
    if domain and domain not in DOMAINS:
        report.error(
            path, 1, "unknown domain %r (valid: %s)" % (domain, ", ".join(DOMAINS))
        )

    confidence = meta.get("confidence")
    if confidence and confidence not in CONFIDENCE:
        report.error(
            path, 1, "unknown confidence %r (valid: %s)" % (confidence, ", ".join(CONFIDENCE))
        )

    status = meta.get("status")
    if status and status not in STATUSES:
        report.error(path, 1, "unknown status %r (valid: %s)" % (status, ", ".join(STATUSES)))
    if status == "superseded" and not meta.get("superseded_by"):
        report.error(path, 1, "status is superseded but superseded_by is empty")
    if status in ("active", "deprecated") and meta.get("superseded_by"):
        report.error(
            path, 1, "superseded_by is set but status is %s" % status
        )

    origin = meta.get("origin")
    if origin and origin not in ORIGINS:
        report.error(path, 1, "unknown origin %r (valid: %s)" % (origin, ", ".join(ORIGINS)))

    verified = meta.get("verified_on")
    if verified and parse_date(verified) is None:
        report.error(path, 1, "verified_on is not a YYYY-MM-DD date: %r" % verified)

    recheck = meta.get("recheck_after")
    if recheck and parse_date(recheck) is None:
        report.error(path, 1, "recheck_after is not a YYYY-MM-DD date: %r" % recheck)

    if not as_list(meta.get("stack")):
        report.error(path, 1, "stack is empty — recall cannot match this entry")

    entry_projects = as_list(meta.get("projects"))
    if not entry_projects:
        report.error(path, 1, "projects is empty — an entry with no evidence is a guess")
    for slug in entry_projects:
        if slug not in projects:
            report.error(path, 1, "no profile at projects/%s.md" % slug)

    for slug in entry_projects:
        profile = projects.get(slug)
        if profile and profile[1].get("origin") == "confidential" and origin != "confidential":
            report.error(
                path, 1, "project %r is confidential, so origin must be confidential" % slug
            )

    for target in as_list(meta.get("related")):
        if target not in ids and target != entry_id:
            report.error(path, 1, "related id does not exist: %r" % target)
    for match in LINK_RE.finditer(body):
        if match.group(1) not in ids:
            report.error(
                path, line_of(body, match.start()), "link to a missing entry: [[%s]]" % match.group(1)
            )

    for link in as_list(meta.get("links")):
        link = str(link)
        if not link.startswith("https://"):
            report.error(path, 1, "links must be https URLs: %r" % link)
        elif IPV4_RE.search(link) or INTERNAL_HOST_RE.search(link):
            report.error(path, 1, "links must point somewhere public: %r" % link)

    if entry_type in TYPES:
        have = {normalize_heading(name) for name in HEADING_RE.findall(body)}
        missing = [name for name in TYPES[entry_type] if normalize_heading(name) not in have]
        if missing:
            report.error(
                path, 1, "%s entry is missing sections: %s" % (entry_type, ", ".join(missing))
            )

    body_lines = len([line for line in body.splitlines() if line.strip()])
    if body_lines > 60:
        report.warn(path, 1, "body is %d non-empty lines; under 60 keeps it readable" % body_lines)
    for block in FENCE_RE.findall(body):
        lines = len(block.splitlines())
        if lines > 30:
            report.warn(path, 1, "snippet is %d lines; keep it at 30 or point at the file" % lines)

    scan_text(
        text,
        path,
        report,
        denylist,
        confidential=origin == "confidential",
        origin_known=bool(origin),
    )


def check_project(path, meta, body, text, denylist, report):
    slug = path.stem
    if meta.get("slug") != slug:
        report.error(path, 1, "slug %r does not match the file name" % meta.get("slug", ""))

    for key in REQUIRED_PROJECT:
        if not meta.get(key):
            report.error(path, 1, "missing required field %r" % key)

    origin = meta.get("origin")
    if origin and origin not in ORIGINS:
        report.error(path, 1, "unknown origin %r (valid: %s)" % (origin, ", ".join(ORIGINS)))
    if origin == "confidential" and not OPAQUE_RE.match(slug):
        report.error(path, 1, "confidential projects need an opaque slug like proj-a1b2, not %r" % slug)
    if origin == "open" and OPAQUE_RE.match(slug):
        report.warn(path, 1, "opaque slug on an open project; did you mean origin: confidential?")

    updated = meta.get("updated")
    if updated and parse_date(updated) is None:
        report.error(path, 1, "updated is not a YYYY-MM-DD date: %r" % updated)

    scan_text(
        text,
        path,
        report,
        denylist,
        confidential=origin == "confidential",
        origin_known=bool(origin),
    )


def check_recommendation(path, meta, body, text, denylist, report, ids):
    domain = meta.get("domain")
    if not domain:
        report.error(path, 1, "missing required field 'domain'")
    elif domain not in DOMAINS:
        report.error(path, 1, "unknown domain %r (valid: %s)" % (domain, ", ".join(DOMAINS)))
    elif path.stem != domain:
        report.error(path, 1, "file name %r does not match domain %r" % (path.stem, domain))

    updated = meta.get("updated")
    if not updated:
        report.error(path, 1, "missing required field 'updated'")
    elif parse_date(updated) is None:
        report.error(path, 1, "updated is not a YYYY-MM-DD date: %r" % updated)

    for match in LINK_RE.finditer(body):
        if match.group(1) not in ids:
            report.error(
                path,
                line_of(body, match.start()),
                "recommendation points at a missing entry: [[%s]]" % match.group(1),
            )

    rows = [line for line in body.splitlines() if line.startswith("| ") and "[[" in line]
    if not rows:
        report.warn(path, 1, "no row cites an entry - every recommendation needs evidence")

    scan_text(text, path, report, denylist, confidential=False, origin_known=True)


# --------------------------------------------------------------------- commands


def _tally(entries, key):
    counts = {}
    for _, meta, _, _ in entries:
        value = str(meta.get(key) or "?")
        counts[value] = counts.get(value, 0) + 1
    return counts


def _fmt(counts):
    return ", ".join("%s %d" % (key, counts[key]) for key in sorted(counts))


def cmd_status(args, kb):
    entries, errors = load_entries(kb)
    projects, _ = load_projects(kb)
    denylist = load_denylist(kb)

    print("kb: %s" % _short(kb))
    recommendations, _ = load_recommendations(kb)
    print(
        "%d %s, %d %s, %d recommendation %s, %d denylist %s"
        % (
            len(entries),
            "entry" if len(entries) == 1 else "entries",
            len(projects),
            "project" if len(projects) == 1 else "projects",
            len(recommendations),
            "page" if len(recommendations) == 1 else "pages",
            len(denylist),
            "term" if len(denylist) == 1 else "terms",
        )
    )
    print()

    for key, label in (("type", "Type"), ("status", "Status"), ("confidence", "Confidence"), ("domain", "Domain")):
        counts = _tally(entries, key)
        if counts:
            print("%-11s %s" % (label, _fmt(counts)))
    print()

    today = datetime.date.today()
    window = datetime.timedelta(days=int(args.months * 30.44))
    due = []
    for path, meta, _, _ in entries:
        if meta.get("status") == "superseded":
            continue
        override = parse_date(meta.get("recheck_after"))
        verified = parse_date(meta.get("verified_on"))
        due_at = override if override else (verified + window if verified else None)
        if due_at and due_at <= today:
            due.append(path.stem)

    types = _tally(entries, "type")
    print("Due for re-verification: %d%s" % (len(due), (" — " + ", ".join(sorted(due)[:5])) if due else ""))

    harvested = sorted(
        (
            (str(meta.get("last_harvest_on") or ""), slug)
            for slug, (path, meta, body, text) in projects.items()
            if meta.get("last_harvest_on")
        ),
        reverse=True,
    )
    if harvested:
        print("Last harvest: %s" % ", ".join("%s %s" % (slug, when) for when, slug in harvested[:4]))
    never = sorted(
        slug for slug, (path, meta, body, text) in projects.items() if not meta.get("last_harvest_on")
    )
    if never:
        print("Never harvested: %s" % ", ".join(never))

    if not types.get("library") and not types.get("tool"):
        print("Gap: no library or tool entries — harvests are skipping the library pass.")
    if types.get("pitfall", 0) > 3 * max(1, types.get("library", 0) + types.get("tool", 0)):
        print("Gap: mostly traps. Solutions and libraries are what get reused.")
    if errors:
        print("%d file(s) could not be read — run kb.py lint" % len(errors))
    return 0


def cmd_lint(args, kb):
    report = Report()
    denylist = load_denylist(kb)
    entries, entry_errors = load_entries(kb)
    projects, project_errors = load_projects(kb)
    recommendations, rec_errors = load_recommendations(kb)

    for path, line, message in entry_errors + project_errors + rec_errors:
        report.error(path, line, message)

    ids = {}
    for path, meta, body, text in entries:
        entry_id = meta.get("id")
        if entry_id:
            if entry_id in ids:
                report.error(
                    path, 1, "duplicate id %r (also in %s)" % (entry_id, ids[entry_id].name)
                )
            else:
                ids[entry_id] = path

    for path, meta, body, text in entries:
        check_entry(path, meta, body, text, projects, denylist, report, ids)

    for slug, (path, meta, body, text) in projects.items():
        check_project(path, meta, body, text, denylist, report)
        for match in LINK_RE.finditer(body):
            if match.group(1) not in ids:
                report.error(
                    path,
                    line_of(body, match.start()),
                    "link to a missing entry: [[%s]]" % match.group(1),
                )

    for stem, (path, meta, body, text) in recommendations.items():
        check_recommendation(path, meta, body, text, denylist, report, ids)

    near_duplicates(entries, report)
    index_warning(kb, report)

    print("kb: %s" % _short(kb))
    report.emit(kb)
    counts = "  %d %s, %d %s, %d recommendation %s" % (
        len(entries),
        "entry" if len(entries) == 1 else "entries",
        len(projects),
        "project" if len(projects) == 1 else "projects",
        len(recommendations),
        "page" if len(recommendations) == 1 else "pages",
    )
    errors = len(report.errors)
    warnings = len(report.rows) - errors
    print(
        "lint: %d error%s, %d warning%s%s"
        % (errors, "" if errors == 1 else "s", warnings, "" if warnings == 1 else "s", counts)
    )
    return 1 if errors else 0


def near_duplicates(entries, report):
    """Warn about two active entries in one domain whose titles are almost the same idea."""
    active = [
        (path, meta)
        for path, meta, _, _ in entries
        if meta.get("status") != "superseded" and meta.get("title")
    ]
    for i, (path_a, a) in enumerate(active):
        for path_b, b in active[i + 1:]:
            if a.get("domain") != b.get("domain"):
                continue
            ratio = difflib.SequenceMatcher(
                None, str(a["title"]).lower(), str(b["title"]).lower()
            ).ratio()
            shared = set(as_list(a.get("tags"))) & set(as_list(b.get("tags")))
            if ratio >= 0.75 or (ratio >= 0.55 and len(shared) >= 2):
                report.warn(
                    path_a, 1,
                    "looks like a duplicate of %s (title %.0f%% alike) — merge, or mark one superseded"
                    % (path_b.stem, ratio * 100),
                )


def index_warning(kb, report):
    path = kb / "INDEX.md"
    if not path.is_file():
        report.warn(path, 1, "INDEX.md is missing — run kb.py index")
        return
    current = path.read_text(encoding="utf-8")
    expected = render_index(kb, current)
    if expected != current:
        report.warn(path, 1, "INDEX.md is out of date — run kb.py index")


def render_index(kb, current):
    entries, _ = load_entries(kb)
    rows = []
    if not entries:
        table = "_No entries yet._"
    else:
        table = "\n".join(
            [
                "| id | title | type | domain | stack | projects | conf | verified |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
            + [index_row(meta) for _, meta, _, _ in sorted(entries, key=index_sort_key)]
        )
    start = current.find(BEGIN)
    end = current.find(END)
    if start < 0 or end < 0 or end < start:
        raise SystemExit("INDEX.md is missing the %s / %s markers" % (BEGIN, END))
    return current[: start + len(BEGIN)] + "\n" + table + "\n" + current[end:]


def index_sort_key(item):
    meta = item[1]
    domain = meta.get("domain", "")
    rank = DOMAINS.index(domain) if domain in DOMAINS else len(DOMAINS)
    return (rank, str(meta.get("id", "")))


def index_row(meta):
    title = str(meta.get("title", "")).replace("|", "/")
    if meta.get("status") in ("superseded", "deprecated"):
        title += " (%s)" % meta["status"]
    projects = ", ".join(as_list(meta.get("projects"))) or "-"
    stack = ", ".join(as_list(meta.get("stack"))) or "-"
    return "| `%s` | %s | %s | %s | %s | %s | %s | %s |" % (
        meta.get("id", ""),
        title,
        meta.get("type", ""),
        meta.get("domain", ""),
        stack,
        projects,
        meta.get("confidence", ""),
        meta.get("verified_on", ""),
    )


def write_atomic(path, text):
    """Write via a temp file and rename, so a concurrent reader never sees a half-written file."""
    tmp = path.with_name(".%s.%d.tmp" % (path.name, os.getpid()))
    tmp.write_text(text, encoding="utf-8")
    os.replace(str(tmp), str(path))


def cmd_index(args, kb):
    path = kb / "INDEX.md"
    if not path.is_file():
        return _fail("INDEX.md is missing in %s" % kb)
    current = path.read_text(encoding="utf-8")
    updated = render_index(kb, current)
    entries, errors = load_entries(kb)

    for error_path, line, message in errors:
        print("%s:%s  error  %s" % (error_path.name, line, message))

    changed = updated != current
    if args.check:
        if changed:
            print("INDEX.md is out of date — run kb.py index")
        return 1 if (errors or changed) else 0

    if changed:
        write_atomic(path, updated)
        print("INDEX.md rewritten")
    else:
        print("INDEX.md already up to date")

    superseded = sum(1 for _, meta, _, _ in entries if meta.get("status") == "superseded")
    spread = {}
    for _, meta, _, _ in entries:
        spread[meta.get("domain", "?")] = spread.get(meta.get("domain", "?"), 0) + 1
    detail = ", ".join("%s %d" % (k, spread[k]) for k in sorted(spread))
    print(
        "%d %s%s%s"
        % (
            len(entries),
            "entry" if len(entries) == 1 else "entries",
            " (%s)" % detail if detail else "",
            ", %d superseded" % superseded if superseded else "",
        )
    )
    return 1 if errors else 0


BRIEF_GROUPS_DICT = {
    "pitfall": "Traps you will hit",
    "decision": "Decisions already made",
    "pattern": "Patterns that fit",
    "solution": "Ready solutions",
    "library": "Libraries and tools",
    "tool": "Libraries and tools",
}

BRIEF_GROUPS = (
    ("pitfall", "Traps you will hit"),
    ("decision", "Decisions already made"),
    ("pattern", "Patterns that fit"),
    ("solution", "Ready solutions"),
    ("library", "Libraries and tools"),
    ("tool", "Libraries and tools"),
)

PROJECTS_LINE = re.compile(r"^projects:[ \t]*\[(.*?)\][ \t]*$", re.MULTILINE)
ENTRIES_HEADING = "## Entries"

PROFILE_STUB = """---
slug: %(slug)s
display: "%(slug)s"
origin: open
stack: [general]
updated: %(today)s
---

# %(slug)s

## What it is

<one or two lines: what it does, who it is for>

## Stack

<replace `general` in the front matter with the real stack>

## Landscape

<where things live: the folders that matter and the five files you always open>

## Non-obvious

<the three to six traps>

## Entries

"""


def add_project_to_entry(text, slug):
    match = PROJECTS_LINE.search(text)
    if not match:
        return text, False
    current = [part.strip() for part in match.group(1).split(",") if part.strip()]
    if slug in current:
        return text, False
    current.append(slug)
    line = "projects: [%s]" % ", ".join(current)
    return text[: match.start()] + line + text[match.end():], True


def add_entry_to_profile(path, entry_id):
    text = path.read_text(encoding="utf-8")
    if "[[%s]]" % entry_id in text:
        return False
    index = text.find(ENTRIES_HEADING)
    if index < 0:
        text = text.rstrip() + "\n\n" + ENTRIES_HEADING + "\n\n- [[%s]]\n" % entry_id
    else:
        after = index + len(ENTRIES_HEADING)
        following = text.find("\n## ", after)
        insert_at = len(text) if following < 0 else following
        text = text[:insert_at].rstrip() + "\n- [[%s]]\n" % entry_id + text[insert_at:]
    path.write_text(text, encoding="utf-8")
    return True


def _term_hits(term, items, exact=3, partial=1):
    score = 0
    for item in items:
        if term == item:
            score += exact
        elif term in item or item in term:
            score += partial
    return score


MANIFESTS = ("composer.json", "package.json", "pubspec.yaml", "requirements.txt", "pyproject.toml")

SKIP_DIRS = {
    ".git", "node_modules", "vendor", "build", "dist", ".dart_tool", ".next", "Pods",
    ".gradle", ".idea", ".vscode", "__pycache__", ".venv", "venv", "target", "coverage",
    ".phpunit.cache", ".mypy_cache", ".ruff_cache", ".freebuff", ".superpowers", ".claude",
    ".openclaw", ".opencode", ".100x", ".agents",
}
LANG_BY_EXT = {
    ".php": "php", ".dart": "dart", ".js": "javascript", ".mjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".py": "python", ".sql": "sql",
    ".rs": "rust", ".go": "go", ".java": "java", ".kt": "kotlin", ".swift": "swift",
    ".rb": "ruby", ".css": "css", ".scss": "css", ".html": "html", ".sh": "shell",
    ".md": "markdown", ".json": "json", ".yaml": "yaml", ".yml": "yaml",
}
CODE_EXTENSIONS = {
    ext for ext, name in LANG_BY_EXT.items() if name not in ("json", "yaml", "markdown")
}
DATA_DIRS = ("storage", "var", "cache", "screenshots", "node_modules")

ENTRY_POINTS = (
    "artisan", "setup/bin/console", "bin/console", "public/index.php", "index.php",
    "lib/main.dart", "main.dart", "manage.py", "main.py", "src/main.rs", "cmd/main.go",
    "src/index.js", "server.js", "index.html",
    "docker-compose.yml", "compose.yaml", "Dockerfile",
)
DOC_DIRS = ("memories", "plans", "bugs", "reports", "notes", "reviews", "study", "skills",
            "skill", "specs", "todo", "logs", "html", "sessions")
READ_FIRST = ("README.md", "readme.md", "README", "docs/Architecture.md",
              "docs/architecture.md", "Architecture.md", "docs/CLAUDE.md",
              "docs/OPERATIONS.md", "docs/memories/MEMORY.md", "CLAUDE.md", "AGENTS.md")


def _walk(root, max_entries=150000):
    files, extensions, top, total_bytes, truncated = 0, {}, {}, 0, False
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith("._")
        )
        rel = os.path.relpath(dirpath, root)
        top_name = rel.split(os.sep)[0] if rel != "." else "(root)"
        for name in filenames:
            if name.startswith("._"):
                continue
            files += 1
            if files > max_entries:
                truncated = True
                return files, extensions, top, total_bytes
            top[top_name] = top.get(top_name, 0) + 1
            ext = os.path.splitext(name)[1].lower()
            extensions[ext] = extensions.get(ext, 0) + 1
            try:
                total_bytes += os.path.getsize(os.path.join(dirpath, name))
            except OSError:
                pass
    return files, extensions, top, total_bytes


def _human(size):
    for unit in ("B", "K", "M", "G"):
        if size < 1024 or unit == "G":
            return "%.1f%s" % (size, unit)
        size /= 1024.0


def _rel_counts(root, name):
    target = root / name
    if not target.is_dir():
        return None
    return sum(1 for entry in target.iterdir() if not entry.name.startswith("._"))


def cmd_study(args, kb):
    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        return _fail("no folder at %s" % root)

    files, extensions, top, total_bytes = _walk(root)
    print("study - %s" % _short(root))
    print(
        "%d files, %s (excluding .git, node_modules, vendor, build and friends)%s"
        % (files, _human(total_bytes), "  [walk truncated]" if files > 150000 else "")
    )
    print()

    languages = {}
    for ext, count in extensions.items():
        if ext in CODE_EXTENSIONS:
            name = LANG_BY_EXT.get(ext, ext)
            languages[name] = languages.get(name, 0) + count
    if languages:
        top_langs = sorted(languages.items(), key=lambda pair: -pair[1])[:6]
        print("Source     %s" % ", ".join("%s %d" % pair for pair in top_langs))
    else:
        print("Source     no code files found - check the path")

    data = []
    for name in DATA_DIRS:
        if name in top:
            data.append("%s %d" % (name, top.pop(name)))
    if data:
        print("Data       %s  (runtime or artefacts, not source)" % ", ".join(data))

    if top:
        top_dirs = sorted(top.items(), key=lambda pair: -pair[1])[:9]
        print("Top dirs   %s" % ", ".join("%s %d" % pair for pair in top_dirs))

    found_entry = [name for name in ENTRY_POINTS if (root / name).exists()]
    if found_entry:
        print("Entry      %s" % ", ".join(found_entry))

    manifests = []
    for name in MANIFESTS:
        if (root / name).exists():
            manifests.append(name)
        for child in sorted(root.glob("*/" + name)):
            if "node_modules" not in child.parts and child.name not in manifests:
                manifests.append("%s/%s" % (child.parent.name, name))
    if manifests:
        print("Manifests  %s" % ", ".join(manifests[:8]))

    docs = root / "docs"
    if docs.is_dir():
        parts = []
        for name in DOC_DIRS:
            count = _rel_counts(root, "docs/" + name)
            if count:
                parts.append("%s %d" % (name, count))
        print("Docs       %s" % (", ".join(parts) if parts else "docs/ exists but is empty"))
    else:
        print("Docs       none - this project has never been documented")

    print()
    print("Read next, in this order:")
    seen = set()
    for name in READ_FIRST:
        if (root / name).is_file() and name not in seen:
            seen.add(name)
            print("  %s" % name)
    for name in found_entry[:2]:
        print("  %s   (entry point - open it, do not assume)" % name)
    print()
    print(
        "Fill Landscape and Architecture notes from what you read here, never from a"
        " directory listing. Then: kb.py deps <same path>."
    )
    return 0


def parse_pubspec(text):
    items, block = [], False
    for line in text.splitlines():
        if re.match(r"^(dependencies|dev_dependencies):", line):
            block = True
            continue
        if re.match(r"^\S", line):
            block = False
            continue
        if block:
            match = re.match(r"^  ([a-z0-9_]+):\s*([^\s#]+)", line)
            if match and match.group(1) != "flutter":
                items.append((match.group(1), match.group(2)))
    return items


def parse_json_manifest(text, keys):
    import json
    try:
        data = json.loads(text)
    except ValueError:
        return []
    items = []
    for key in keys:
        for name, version in (data.get(key) or {}).items():
            items.append((name, str(version)))
    return sorted(items)


def parse_requirements(text):
    items = []
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if not line:
            continue
        match = re.match(r"^([A-Za-z0-9_.\-]+)\s*(.*)$", line)
        if match:
            items.append((match.group(1), match.group(2).strip() or "*"))
    return items


def parse_pyproject(text):
    items = []
    for line in text.splitlines():
        for quoted in re.findall(r"\"([^\"]+)\"|'([^']+)'", line):
            value = (quoted[0] or quoted[1]).strip()
            if re.match(r"^[A-Za-z0-9_.\-]+\s*[<>=~!]", value):
                name = re.split(r"[<>=~!]", value)[0].strip()
                items.append((name, value[len(name):].strip()))
    return items


def cmd_deps(args, kb):
    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        return _fail("no folder at %s" % root)

    paths = []
    for name in MANIFESTS:
        paths.extend(sorted(root.glob(name)))
        paths.extend(sorted(root.glob("*/" + name)))
    paths = [p for p in paths if "node_modules" not in p.parts and not p.name.startswith("._")]

    if not paths:
        print("no manifest found in %s (looked one level down too)" % root)
        return 0

    total = 0
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.name == "composer.json":
            items = parse_json_manifest(text, ("require", "require-dev"))
        elif path.name == "package.json":
            items = parse_json_manifest(text, ("dependencies", "devDependencies"))
        elif path.name == "pubspec.yaml":
            items = parse_pubspec(text)
        elif path.name == "requirements.txt":
            items = parse_requirements(text)
        else:
            items = parse_pyproject(text)

        items = [item for item in items if item[0].lower() not in ("php", "sdk")]
        if not items:
            continue
        total += len(items)
        try:
            shown = str(path.relative_to(root))
        except ValueError:
            shown = str(path)
        print("%s  (%d)" % (shown, len(items)))
        for name, version in items:
            print("  %-34s %s" % (name, version))
        print()

    print("%d dependencies across %d manifest%s. Put the ones that earned their place in"
          " the project's ## Libraries section, with the reason." % (total, len(paths), "" if len(paths) == 1 else "s"))
    return 0


def cmd_brief(args, kb):
    entries, _ = load_entries(kb)
    projects, _ = load_projects(kb)
    terms = [word.lower() for word in args.words]

    buckets = {}
    for path, meta, body, text in entries:
        if meta.get("status") == "superseded":
            continue
        stack = [str(item).lower() for item in as_list(meta.get("stack"))]
        tags = [str(tag).lower() for tag in as_list(meta.get("tags"))]
        score = sum(_term_hits(term, stack) for term in terms)
        score += sum(_term_hits(term, tags, exact=1, partial=1) for term in terms)
        if score <= 0:
            continue
        group = BRIEF_GROUPS_DICT.get(meta.get("type"), "Other")
        buckets.setdefault(group, []).append((score, path.stem, meta))

    similar = []
    for slug, (path, meta, body, text) in projects.items():
        stack = [str(item).lower() for item in as_list(meta.get("stack"))]
        if not stack:
            continue
        matched = sorted(
            {item for item in stack for term in terms if term == item or term in item or item in term}
        )
        if matched:
            similar.append((len(matched), slug, meta, matched))
    similar.sort(key=lambda row: (-row[0], row[1]))

    print("Seed - %s" % ", ".join(args.words))
    print()

    total = 0
    printed = set()
    for _, label in BRIEF_GROUPS:
        if label in printed:
            continue
        printed.add(label)
        rows = buckets.get(label)
        if not rows:
            continue
        rows.sort(key=lambda row: (-row[0], row[1]))
        total += len(rows)
        print("%s (%d)" % (label, len(rows)))
        for score, entry_id, meta in rows[: args.limit]:
            count = len(as_list(meta.get("projects")))
            print(
                "  %-36s %2d proj  %-11s %-10s %s"
                % (
                    entry_id,
                    count,
                    meta.get("confidence", "?"),
                    meta.get("verified_on", "?"),
                    meta.get("title", ""),
                )
            )
        print()

    other = buckets.get("Other")
    if other:
        other.sort(key=lambda row: (-row[0], row[1]))
        total += len(other)
        print("Other (%d)" % len(other))
        for score, entry_id, meta in other[: args.limit]:
            print("  %-36s %s" % (entry_id, meta.get("title", "")))
        print()

    if similar:
        print("Projects on a similar stack")
        for count, slug, meta, matched in similar[:5]:
            print(
                "  %-20s %2d overlap  (%s)"
                % (slug, count, ", ".join(matched))
            )
            print("  %-20s projects/%s.md" % ("", slug))
        print()

    rec_root = kb / "recommendations"
    if rec_root.is_dir():
        recs = []
        for path in sorted(rec_root.glob("*.md")):
            if path.name.startswith("_"):
                continue
            text = path.read_text(encoding="utf-8")
            meta, body, _ = split_front_matter(text)
            rows = len([line for line in body.splitlines() if line.startswith("| ") and "[[" in line])
            if rows:
                recs.append(
                    "recommendations/%s  %d rows, updated %s"
                    % (path.name, rows, meta.get("updated", "?"))
                )
        if recs:
            print("Recommendations on file")
            for line in recs:
                print("  %s" % line)
            print()

    if total == 0 and not similar:
        print("Nothing in the KB matches this stack.")
        print("Treat the project as unharvested; the first harvest is what seeds the next one.")
        return 0

    print(
        "%d %s, %d similar %s. Read the traps first, then the profiles."
        % (
            total,
            "entry" if total == 1 else "entries",
            len(similar),
            "project" if len(similar) == 1 else "projects",
        )
    )
    return 0


def cmd_link(args, kb):
    slug = args.slug
    entries, _ = load_entries(kb)
    by_id = {meta.get("id"): path for path, meta, _, _ in entries}
    projects_dir = kb / "projects"
    profile = projects_dir / ("%s.md" % slug)
    created = False

    if not profile.is_file():
        projects_dir.mkdir(parents=True, exist_ok=True)
        profile.write_text(
            PROFILE_STUB % {"slug": slug, "today": datetime.date.today().isoformat()},
            encoding="utf-8",
        )
        created = True

    linked, already, missing = [], [], []
    for entry_id in args.ids:
        if entry_id not in by_id:
            missing.append(entry_id)
            continue
        path = by_id[entry_id]
        text = path.read_text(encoding="utf-8")
        text, changed = add_project_to_entry(text, slug)
        if changed:
            path.write_text(text, encoding="utf-8")
            add_entry_to_profile(profile, entry_id)
            linked.append(entry_id)
        else:
            already.append(entry_id)

    for entry_id in missing:
        print("  error  no entry with id %r" % entry_id)

    index_path = kb / "INDEX.md"
    current = index_path.read_text(encoding="utf-8")
    updated = render_index(kb, current)
    if updated != current:
        write_atomic(index_path, updated)
        print("INDEX.md rewritten")

    if created:
        print("created profile projects/%s.md" % slug)
    if linked:
        print(
            "linked %d %s to %s"
            % (len(linked), "entry" if len(linked) == 1 else "entries", slug)
        )
    if already:
        print("already linked: %s" % ", ".join(already))
    print("now run: python3 %s lint" % os.path.join(kb, "bin", "kb.py"))
    return 1 if missing else 0


def cmd_lint_alias(args, kb):
    return cmd_lint(args, kb)


def cmd_search(args, kb):
    entries, _ = load_entries(kb)
    terms = [word.lower() for word in args.words]
    scored = []

    for path, meta, body, text in entries:
        if args.type and meta.get("type") != args.type:
            continue
        if args.domain and meta.get("domain") != args.domain:
            continue
        if args.project and args.project not in as_list(meta.get("projects")):
            continue
        if not args.all and meta.get("status") == "superseded":
            continue

        entry_id = str(meta.get("id", "")).lower()
        title = str(meta.get("title", "")).lower()
        tags = [str(tag).lower() for tag in as_list(meta.get("tags"))]
        stack = [str(item).lower() for item in as_list(meta.get("stack"))]
        haystack = body.lower()

        score = 0
        for term in terms:
            if term in entry_id:
                score += 5
            if term in title:
                score += 4
            if any(term == tag or term in tag for tag in tags):
                score += 4
            if any(term == item or term in item for item in stack):
                score += 3
            if term in haystack:
                score += 1
        for related in args.words:
            if related.lower() in str(meta.get("domain", "")).lower():
                score += 2
        if score:
            scored.append((score, meta))

    scored.sort(key=lambda pair: (-pair[0], str(pair[1].get("id", ""))))
    for score, meta in scored[: args.limit]:
        print(
            "%4d  %-34s %-9s %-8s %s"
            % (
                score,
                meta.get("id", ""),
                meta.get("type", ""),
                meta.get("domain", ""),
                meta.get("title", ""),
            )
        )

    if not scored:
        ids = [str(meta.get("id", "")) for _, meta, _, _ in entries]
        tags = sorted({str(tag) for _, meta, _, _ in entries for tag in as_list(meta.get("tags"))})
        close = difflib.get_close_matches(" ".join(terms), ids + tags, n=3, cutoff=0.5)
        print("no matches")
        if close:
            print("did you mean: %s" % ", ".join(close))
        return 0

    print("\n%d of %d entries" % (len(scored[: args.limit]), len(entries)))
    return 0


def cmd_stale(args, kb):
    entries, _ = load_entries(kb)
    today = datetime.date.today()
    default_window = datetime.timedelta(days=int(args.months * 30.44))
    rows = []

    for path, meta, body, text in entries:
        if meta.get("status") == "superseded" and not args.all:
            continue
        due = parse_date(meta.get("recheck_after"))
        if due is None:
            verified = parse_date(meta.get("verified_on"))
            if verified is None:
                rows.append((str(meta.get("id", "")), "?", "no valid verified_on"))
                continue
            due = verified + default_window
            age = (today - verified).days
            reason = "verified %d days ago" % age
        else:
            reason = "recheck due %s" % due.isoformat()
        if due <= today:
            rows.append((str(meta.get("id", "")), meta.get("verified_on", "?"), reason))

    if rows:
        for entry_id, verified, reason in sorted(rows):
            print("%-38s %-12s %s" % (entry_id, verified, reason))
        print("\n%d %s due — re-verify, then bump verified_on" % (
            len(rows), "entry" if len(rows) == 1 else "entries"))
    else:
        print("nothing due for re-verification")

    unverified = []
    for path, meta, body, text in entries:
        if meta.get("status") != "active" or meta.get("confidence") != "unverified":
            continue
        verified = parse_date(meta.get("verified_on"))
        if verified and (today - verified).days > 60:
            unverified.append((str(meta.get("id", "")), meta.get("verified_on", "?")))
    if unverified:
        print("\nactive but unverified for more than 60 days — verify it or drop it:")
        for entry_id, verified in sorted(unverified):
            print("%-38s %-12s" % (entry_id, verified))
    return 0


def cmd_export(args, kb):
    """Write the entire base as one deterministic markdown file.

    The same idea as the Reference project's `/api/reference.md`: any agent
    that needs the KB reads one file instead of walking the folder. Output
    order depends only on file content, so two runs on the same base agree
    byte for byte.
    """
    entries, errors = load_entries(kb)
    recommendations, _ = load_recommendations(kb)
    projects, _ = load_projects(kb)

    active = [item for item in entries if item[1].get("status") == "active"]
    out = []
    out.append(
        "<!-- dev-knowledge export · %d active of %d entries · %d projects -->"
        % (len(active), len(entries), len(projects))
    )
    out.append("")
    out.append("# dev-knowledge export")
    out.append("")
    out.append(
        "The whole base in one deterministic file: what to reach for per domain, "
        "the packages, repos and docs on file, every entry, every project. Rows "
        "citing an `[[entry-id]]` are evidence-backed; rows citing only a URL are "
        "leads we studied, not findings. Open questions live in each page's "
        "`Not decided yet`. Read the cited entry for the `When not to use` before "
        "you defend or override a choice."
    )
    out.append("")

    # --- recommendations, in the canonical domain order -----------------------
    domain_parts = []
    for domain in DOMAINS:
        item = recommendations.get(domain)
        if not item:
            continue
        _, _, body, _ = item
        tables = []
        for part in re.split(r"^##[ \t]+", body, flags=re.MULTILINE)[1:]:
            name, _, rest = part.partition("\n")
            chunk = []
            for line in rest.splitlines():
                if line.lstrip().startswith("|"):
                    chunk.append(line.rstrip())
                elif chunk:
                    tables.append((name.strip(), chunk))
                    chunk = []
            if chunk:
                tables.append((name.strip(), chunk))
        rows = [
            (name, chunk)
            for name, chunk in tables
            if len(chunk) >= 2
            and any("[[" in line or "https://" in line for line in chunk[1:])
        ]
        if rows:
            domain_parts.append((domain, rows))
    if domain_parts:
        out.append("## Recommendations by domain")
        for domain, rows in domain_parts:
            out.append("")
            out.append("### %s" % domain)
            for name, chunk in rows:
                out.append("")
                out.append("#### %s" % name)
                out.append("")
                out.extend(chunk)
        out.append("")

    # --- every external link the entries carry --------------------------------
    link_map = {}
    for _, meta, _, _ in sorted(entries, key=lambda i: str(i[1].get("id", ""))):
        for link in as_list(meta.get("links")):
            link_map.setdefault(link, []).append(str(meta.get("id", "")))
    if link_map:
        out.append("## Packages, repos and docs on file")
        out.append("")
        for link in sorted(link_map):
            out.append("- %s — %s" % (link, ", ".join("`%s`" % i for i in link_map[link])))
        out.append("")

    # --- the full entry index -------------------------------------------------
    out.append("## Every entry")
    out.append("")
    out.extend(
        [
            "| id | title | type | domain | stack | projects | conf | verified |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        + [index_row(meta) for _, meta, _, _ in sorted(entries, key=index_sort_key)]
    )
    out.append("")

    # --- projects -------------------------------------------------------------
    if projects:
        out.append("## Projects")
        out.append("")
        for slug in sorted(projects):
            _, meta, body, _ = projects[slug]
            ids = sorted(set(LINK_RE.findall(body)))
            stack = ", ".join(as_list(meta.get("stack"))) or "-"
            entries_text = ", ".join("`%s`" % i for i in ids) or "-"
            out.append(
                "- **%s** (%s) — stack: %s — entries: %s"
                % (slug, meta.get("origin", "open"), stack, entries_text)
            )
        out.append("")

    if errors:
        sys.stderr.write(
            "kb: export skipped %d entry file(s) with broken front matter - run lint\n" % len(errors)
        )
    destination = Path(args.out).expanduser().resolve() if args.out else kb / "export.md"
    write_atomic(destination, "\n".join(out).rstrip() + "\n")
    print(
        "export: %s (%d active entries, %d projects, %d links)"
        % (_short(destination), len(active), len(projects), len(link_map))
    )
    return 0


def cmd_capture(args, kb):
    """Write a Level A/B draft entry to pending/ with full front matter and a typed body."""
    entry_id = str(args.id).strip()
    if not ID_RE.match(entry_id):
        return _fail("id is not kebab-case: %r" % entry_id)
    if args.type not in TYPES:
        return _fail("type must be one of: %s" % ", ".join(sorted(TYPES)))
    if args.domain not in DOMAINS:
        return _fail("domain must be one of: %s" % ", ".join(DOMAINS))
    confidence = args.confidence or "unverified"
    if confidence not in CONFIDENCE:
        return _fail("confidence must be one of: %s" % ", ".join(CONFIDENCE))
    if not args.stack:
        return _fail("--stack is required — it is the retrieval key")
    if not args.tags:
        return _fail("--tags is required — problem words, not technology words")
    if not args.project:
        return _fail("--project is required — an entry with no project has no evidence")

    entries, _ = load_entries(kb)
    existing = {str(meta.get("id")): path for path, meta, _, _ in entries}
    if entry_id in existing:
        return _fail(
            "entry %s already exists at %s — update it instead of capturing a copy"
            % (entry_id, _short(existing[entry_id]))
        )

    pending_root = kb / "pending"
    pending_root.mkdir(parents=True, exist_ok=True)
    target = pending_root / ("%s.md" % entry_id)
    if target.exists():
        return _fail("draft pending/%s.md already exists" % entry_id)

    title = str(args.title).strip()
    today = datetime.date.today().isoformat()
    lines = [
        "---",
        "id: %s" % entry_id,
        "type: %s" % args.type,
        "title: %s" % title,
        "domain: %s" % args.domain,
        "tags: [%s]" % args.tags,
        "stack: [%s]" % args.stack,
        "verified_on: %s" % today,
        "confidence: %s" % confidence,
        "status: active",
        "origin: open",
        "projects: [%s]" % args.project,
        "related: []",
        "---",
        "",
        "# %s" % title,
        "",
    ]
    for section in TYPES[args.type]:
        lines += ["## %s" % section, "", "<fill this in — what happened, what it means>", ""]
    lines += ["## Sources", "", "<project, date, the doc or commit that shows it>", ""]
    write_atomic(target, "\n".join(lines))
    print("draft written: pending/%s.md" % entry_id)
    print("next: fill the body, then `kb.py pending` to list, `kb.py promote %s` to publish" % entry_id)
    return 0


def cmd_pending(args, kb):
    root = kb / "pending"
    files = sorted(root.glob("*.md")) if root.is_dir() else []
    if not files:
        print("no pending drafts")
        return 0
    for path in files:
        meta, body, _ = split_front_matter(path.read_text(encoding="utf-8"))
        filled = "<fill this in" not in body
        print(
            "%-38s %-9s %-11s %s%s"
            % (
                meta.get("id", path.stem),
                meta.get("type", "?"),
                meta.get("confidence", "?"),
                meta.get("title", ""),
                "" if filled else "   (body not filled)",
            )
        )
    print("\n%d draft%s — `kb.py promote <id>` publishes, --discard drops it" % (
        len(files), "" if len(files) == 1 else "s"))
    return 0


def cmd_promote(args, kb):
    pending_root = kb / "pending"
    src = pending_root / ("%s.md" % args.id)
    if args.discard:
        if not src.is_file():
            return _fail("no draft pending/%s.md" % args.id)
        src.unlink()
        print("discarded pending/%s.md" % args.id)
        return 0
    if not src.is_file():
        return _fail("no draft pending/%s.md — run capture first" % args.id)
    text = src.read_text(encoding="utf-8")
    if "<fill this in" in text:
        return _fail("draft still has unfilled sections — finish the body before promoting")
    dest = kb / "entries" / ("%s.md" % args.id)
    if dest.exists():
        return _fail("entries/%s.md already exists — promoting would duplicate it" % args.id)
    write_atomic(dest, text)
    src.unlink()
    print("promoted pending/%s.md -> entries/%s.md" % (args.id, args.id))
    index_path = kb / "INDEX.md"
    current = index_path.read_text(encoding="utf-8")
    updated = render_index(kb, current)
    if updated != current:
        write_atomic(index_path, updated)
        print("INDEX.md rewritten")
    print("now gate on lint: python3 %s lint" % os.path.join(str(kb), "bin", "kb.py"))
    return 0


def cmd_onboard(args, kb):
    """One report for an unfamiliar project: study + deps + brief, then the next steps."""
    import io
    from contextlib import redirect_stdout

    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        return _fail("no folder at %s" % root)

    buffer = io.StringIO()
    with redirect_stdout(buffer):
        cmd_study(argparse.Namespace(path=str(root)), kb)
        print()
        cmd_deps(argparse.Namespace(path=str(root)), kb)
        print()
        if args.words:
            cmd_brief(argparse.Namespace(words=list(args.words), limit=args.limit), kb)
        else:
            print("(no stack words given — rerun with 2-3 words from the stack for recall hits)")
    print(buffer.getvalue().rstrip())

    slug = args.slug or root.name.lower().replace("_", "-")
    print()
    print("onboard:")
    print("  1. fill `What it is` / `Stack` / `Landscape` in projects/%s.md — from what you read" % slug)
    print("  2. kb.py link %s" % slug)
    print("  3. run a harvest for the real entries")
    return 0


def cmd_refresh(args, kb):
    """Git-based drift report: has a project profile fallen behind its repository?"""
    import subprocess

    projects, _ = load_projects(kb)
    if args.slug not in projects:
        return _fail("no profile projects/%s.md — run link first" % args.slug)
    _, meta, _, _ = projects[args.slug]
    updated = parse_date(meta.get("updated"))
    if updated is None:
        return _fail("profile %s has no valid updated date" % args.slug)
    root = Path(args.path).expanduser().resolve()
    if not root.is_dir():
        return _fail("no folder at %s" % root)
    since = updated.isoformat()

    print("refresh %s — profile updated %s" % (args.slug, since))
    commits = []
    try:
        log = subprocess.run(
            ["git", "-C", str(root), "log", "--oneline", "--since", since],
            capture_output=True, text=True, timeout=15,
        )
        commits = [line for line in log.stdout.splitlines() if line.strip()]
    except (OSError, subprocess.TimeoutExpired):
        pass
    if commits:
        print("git: %d commit(s) since then, recent subjects:" % len(commits))
        for line in commits[:5]:
            print("  " + line)
    else:
        print("git: no commits since then (or not a git repo)")

    drifted = []
    for name in MANIFESTS:
        for candidate in [root / name] + sorted(root.glob("*/" + name)):
            try:
                if candidate.is_file() and datetime.datetime.fromtimestamp(
                    candidate.stat().st_mtime
                ).date() > updated:
                    drifted.append(str(candidate.relative_to(root)))
            except OSError:
                pass
    if drifted:
        print("manifests touched since %s: %s" % (since, ", ".join(sorted(set(drifted)))))
        print("  -> re-run deps and reconcile the profile's ## Libraries section")
    else:
        print("manifests: none touched since %s" % since)

    new_docs = 0
    docs = root / "docs"
    if docs.is_dir():
        for p in docs.rglob("*"):
            if p.is_file() and not p.name.startswith("._"):
                try:
                    if datetime.date.fromtimestamp(p.stat().st_mtime) > updated:
                        new_docs += 1
                except OSError:
                    pass
    if new_docs:
        print("docs: %d file(s) newer than %s — a harvest has new sources" % (new_docs, since))

    drift = bool(commits) or bool(drifted) or new_docs > 0
    print()
    if drift:
        print("verdict: profile looks stale — refresh What it is / Landscape / Libraries, bump updated")
        print("changed decisions become their own entries; never overwrite the old record")
    else:
        print("verdict: profile is current; nothing to do")
    return 0


def _fail(message):
    sys.stderr.write("kb: %s\n" % message)
    return 1


# --------------------------------------------------------------------- entry point


def main(argv):
    parser = argparse.ArgumentParser(prog="kb.py", description=__doc__.splitlines()[0])
    parser.add_argument("--kb", help="knowledge base folder (default: %s)" % DEFAULT_KB)
    sub = parser.add_subparsers(dest="command")

    index = sub.add_parser("index", help="rebuild INDEX.md")
    index.add_argument("--check", action="store_true", help="report only, do not write")

    sub.add_parser("lint", help="check schema, links, secrets and confidentiality")

    study = sub.add_parser("study", help="read a project folder and describe its real shape")
    study.add_argument("path")

    deps = sub.add_parser("deps", help="libraries a project declares, from its manifests")
    deps.add_argument("path")

    status = sub.add_parser("status", help="one screen on the health of the base")
    status.add_argument("--months", type=float, default=9.0)

    brief = sub.add_parser("brief", help="what the KB already knows about a stack")
    brief.add_argument("words", nargs="+")
    brief.add_argument("--limit", type=int, default=6)

    link = sub.add_parser("link", help="attach a project to entries, creating its profile")
    link.add_argument("slug")
    link.add_argument("ids", nargs="*")

    search = sub.add_parser("search", help="rank entries by keyword")
    search.add_argument("words", nargs="+")
    search.add_argument("--type", help="only this entry type")
    search.add_argument("--domain", help="only this domain")
    search.add_argument("--project", help="only entries that name this project slug")
    search.add_argument("--limit", type=int, default=12)
    search.add_argument("--all", action="store_true", help="include superseded entries")

    stale = sub.add_parser("stale", help="entries due for re-verification")
    stale.add_argument("--months", type=float, default=9.0)
    stale.add_argument("--all", action="store_true", help="include superseded entries")

    export = sub.add_parser(
        "export", help="write the whole base as one deterministic markdown file"
    )
    export.add_argument("--out", help="destination file (default: <kb>/export.md)")

    onboard = sub.add_parser("onboard", help="study + deps + brief for an unfamiliar project")
    onboard.add_argument("path")
    onboard.add_argument("words", nargs="*")
    onboard.add_argument("--slug", help="profile slug hint (default: folder name)")
    onboard.add_argument("--limit", type=int, default=6)

    refresh = sub.add_parser("refresh", help="git-based drift report for a project profile")
    refresh.add_argument("slug")
    refresh.add_argument("path")

    capture = sub.add_parser("capture", help="write a draft entry to pending/ (Level A/B capture)")
    capture.add_argument("id")
    capture.add_argument("--title", required=True)
    capture.add_argument("--type", required=True, help="one of: %s" % ", ".join(sorted(TYPES)))
    capture.add_argument("--domain", required=True, help="one of: %s" % ", ".join(DOMAINS))
    capture.add_argument("--project", required=True, help="slug of the evidence project")
    capture.add_argument("--tags", required=True, help="problem words, comma separated")
    capture.add_argument("--stack", required=True, help="retrieval key, comma separated")
    capture.add_argument("--confidence", help="verified | tested-once | unverified (default: unverified)")

    sub.add_parser("pending", help="list draft entries waiting in pending/")

    promote = sub.add_parser("promote", help="publish a pending draft into entries/")
    promote.add_argument("id")
    promote.add_argument("--discard", action="store_true", help="drop the draft instead")

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 0

    kb = resolve_kb(args.kb)
    if not kb.is_dir():
        return _fail("no knowledge base at %s (set %s or pass --kb)" % (kb, KB_ENV))

    handlers = {
        "index": cmd_index,
        "study": cmd_study,
        "deps": cmd_deps,
        "status": cmd_status,
        "brief": cmd_brief,
        "link": cmd_link,
        "lint": cmd_lint_alias,
        "search": cmd_search,
        "stale": cmd_stale,
        "export": cmd_export,
        "onboard": cmd_onboard,
        "refresh": cmd_refresh,
        "capture": cmd_capture,
        "pending": cmd_pending,
        "promote": cmd_promote,
    }
    return handlers[args.command](args, kb)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
