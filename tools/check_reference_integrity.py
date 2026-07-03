#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_reference_integrity.py — file-reference integrity check (publication plan phase 7).

Every file reference in the governance documents shall be classifiable as one of:

  (a) exists      : resolves to a file or directory in the working tree
                    (path-relative to the project root, or unique by filename)
  (b) mapping     : an old (pre-rename) name listed in CHANGELOG's filename
                    mapping table, or under a directory prefix mapped there
  (c) local-only  : under an ADR-008 local-only intake directory or another
                    gitignored local artifact (config.local, PROMPT-*,
                    cowork-configurations.md, _backups/) — expected to be
                    absent from Git and possibly from other working copies
  (d) archive     : under 00_admin/historik/, _arkiv/, _sources/, or an
                    archived version filename (cowork-*_v0_NN*)
  (e) template    : a placeholder/pattern, not a concrete file (contains
                    glob characters or placeholder tokens like YYYY, v0.NN)
  (f) example     : a generic example filename the standard/docs mention
                    without implying project presence (allowlisted)

Anything else is UNCLASSIFIED and fails the gate (exit code 1).

Extraction contract: references are collected ONLY from backtick-quoted spans
and markdown link targets — prose mentions without backticks are out of scope.
A token counts as file-ish if it has a known file extension, is a known
extensionless artifact name (.gitignore, .env, LICENSE, .git), or ends with
a path separator (directory reference).

Checked documents: CHANGELOG.md, 00_admin/DECISIONS.md, 00_admin/HANDOVER.md,
01_docs/ARCHITECTURE.md, 01_docs/USER_GUIDE.md.

Stdlib-only, read-only, explicit UTF-8 (B8). --json for machine-readable
output. --check-file <path> appends an extra document (used by the self-test).
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

DOCS = [
    "CHANGELOG.md",
    "00_admin/DECISIONS.md",
    "00_admin/HANDOVER.md",
    "01_docs/ARCHITECTURE.md",
    "01_docs/USER_GUIDE.md",
]

EXTENSIONS = (
    "md", "py", "yml", "yaml", "json", "txt", "zip", "ps1", "skill",
    "example", "local", "gdoc", "toml", "lock", "csv", "log", "db",
    "eml", "mbox", "srt", "env", "bak", "tmp", "gitignore",
)
BARE_NAMES = {".gitignore", ".env", ".git", "LICENSE", "LICENSE.md",
              "LICENSE-CODE", "config.example", "config.local"}

# Generic example filenames/directories that the documents mention as
# illustrations without implying they exist in this project: the B9 standard
# tree's unused directories, the session outputs folder, and rejected
# ADR alternatives.
EXAMPLE_ALLOWLIST = {
    "requirements.txt", "pyproject.toml", "requirements-dev.txt",
    "requirements.lock", "_interrupt.py", "uninstall.php",
    "LICENSE-CODE",  # created in phase 8 for the public artifact
    "05_logs/", "06_exports/", "worktrees/", "outputs/",
    "03_src/tools/publication/",  # rejected alternative in ADR-015
}

# Files that existed, were referenced in (correct) historical entries, and
# were later deleted by an explicit user decision (phase 1 untracked-file
# sorting). The reference is historically accurate; the file is gone.
DELETED_BY_DECISION = {"files.zip"}

LOCAL_ONLY_PREFIXES = (
    "02_data/incoming_proposals/", "02_data/incoming_lessons/",
    "02_data/inkommande_forslag/", "02_data/inkommande_lessons/",
    "_backups/",
)
LOCAL_ONLY_NAMES = {"config.local", "cowork-configurations.md", ".env"}
LOCAL_ONLY_PATTERNS = (re.compile(r"^PRIVAT_"), re.compile(r"^PROMPT-"),
                       re.compile(r"^config\.local\."))

ARCHIVE_PREFIXES = ("00_admin/historik/", "_arkiv/", "_sources/", "historik/")
ARCHIVE_NAME_RE = re.compile(
    r"^cowork-(projektinstruktioner|tillampningsbilaga)(_v0_\d+(_\d+)?)?\.(md|gdoc)$")

TEMPLATE_CHARS = set("*<>{}$%?|")
TEMPLATE_TOKENS = ("YYYY", "MM-DD", "HHMMSS", "v0.NN", "v0.xx", "0.NN",
                   "N.NN", "_vN", "your-", "<issue", "x.db", "...")
BARE_EXTENSION_RE = re.compile(r"^\.[a-z0-9]{1,7}$")

BACKTICK_RE = re.compile(r"`([^`\n]+)`")
MDLINK_RE = re.compile(r"\]\(([^)\s]+)\)")
TOKEN_RE = re.compile(
    r"[A-Za-z0-9_.\-/\\%$*{}<>åäöÅÄÖ ]+\.(?:" + "|".join(EXTENSIONS) + r")\b"
    r"|[A-Za-z0-9_.\-/\\]+[/\\]$")


def norm(token: str) -> str:
    t = token.strip().strip("'\"").replace("\\", "/")
    t = re.sub(r"^\./", "", t)
    t = t.lstrip("!")  # .gitignore negation prefix
    return t


def is_fileish(token: str) -> bool:
    t = norm(token)
    if BARE_EXTENSION_RE.match(t) and t not in BARE_NAMES:
        return False  # a bare extension mention (`.md`, `.skill`), not a file
    if t in BARE_NAMES or t in EXAMPLE_ALLOWLIST:
        return True
    if t.endswith("/"):
        return True
    return bool(re.search(r"\.(?:" + "|".join(EXTENSIONS) + r")$", t))


def extract_references(text: str):
    refs = []
    for m in BACKTICK_RE.finditer(text):
        span = m.group(1)
        # A span with whitespace is a command line or prose — extract file
        # tokens from it; never treat the whole span as one reference.
        if " " not in span and is_fileish(span):
            refs.append(norm(span))
            continue
        for tm in TOKEN_RE.finditer(span):
            tok = norm(tm.group(0))
            if " " in tok:
                tok = tok.split()[-1]
            if is_fileish(tok):
                refs.append(tok)
    for m in MDLINK_RE.finditer(text):
        target = norm(m.group(1))
        if not target.startswith(("http://", "https://", "#")) and is_fileish(target):
            refs.append(target)
    return refs


def parse_mapping_table(changelog_text: str):
    """Old-name column of the filename mapping table at the top of CHANGELOG."""
    mapped_files, mapped_prefixes = set(), set()
    section = changelog_text.split("In reverse chronological order.")[0]
    for line in section.splitlines():
        if not line.startswith("|") or "---" in line:
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        for m in BACKTICK_RE.finditer(cells[0]):
            old = norm(m.group(1))
            if old.endswith("/"):
                mapped_prefixes.add(old)
            elif old:
                mapped_files.add(old)
    return mapped_files, mapped_prefixes


class Classifier:
    def __init__(self, root: Path, mapped_files, mapped_prefixes):
        self.root = root
        self.mapped_files = mapped_files
        self.mapped_prefixes = mapped_prefixes
        self.name_index = {}
        for p in root.rglob("*"):
            rel = p.relative_to(root).as_posix()
            if rel.startswith(".git/"):
                continue
            self.name_index.setdefault(p.name, []).append(rel)

    def classify(self, ref: str) -> str:
        r = ref.rstrip("/")
        name = r.split("/")[-1]
        if any(c in TEMPLATE_CHARS for c in ref) or \
           any(t in ref for t in TEMPLATE_TOKENS):
            return "template"
        if ref in EXAMPLE_ALLOWLIST or name in EXAMPLE_ALLOWLIST or \
           (ref.endswith("/") and ref in EXAMPLE_ALLOWLIST):
            return "example"
        if name in DELETED_BY_DECISION:
            return "deleted-by-decision"
        # exists: as path from root, or unique/known by filename.
        # Extensionless artifact names (LICENSE) match pattern-tolerantly
        # (LICENSE.md counts — the verification-predicate lesson, LESSONS L3).
        if (self.root / r).exists():
            return "exists"
        if "/" not in r and name in self.name_index:
            return "exists"
        if "." not in name and any(k == name or k.startswith(name + ".")
                                   for k in self.name_index):
            return "exists"
        # archive
        if any(ref.startswith(p) for p in ARCHIVE_PREFIXES) or \
           ARCHIVE_NAME_RE.match(name):
            return "archive"
        # mapping
        if r in self.mapped_files or name in {m.split("/")[-1] for m in self.mapped_files}:
            return "mapping"
        if any(ref.startswith(p) for p in self.mapped_prefixes):
            return "mapping"
        # bare old directory names (mapped prefixes referenced without 02_data/)
        if ref.endswith("/") and any(p.endswith("/" + ref) for p in self.mapped_prefixes):
            return "mapping"
        # local-only (incl. gitignored *.log/*.tmp/*.bak per project .gitignore)
        if any(ref.startswith(p) for p in LOCAL_ONLY_PREFIXES) or \
           name in LOCAL_ONLY_NAMES or \
           name.endswith((".log", ".tmp", ".bak")) or \
           any(pat.match(name) for pat in LOCAL_ONLY_PATTERNS):
            return "local-only"
        # path under an existing local-only/archive parent that is gitignored
        if name in self.name_index:
            return "exists"
        return "UNCLASSIFIED"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path,
                        default=Path(__file__).resolve().parent.parent.parent)
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--check-file", type=Path, action="append", default=[],
                        help="extra document(s) to check (self-test hook)")
    args = parser.parse_args(argv)

    changelog_path = args.root / "CHANGELOG.md"
    if not changelog_path.is_file():
        print(f"ERROR: {changelog_path} not found", file=sys.stderr)
        return 2
    changelog_text = unicodedata.normalize(
        "NFC", changelog_path.read_text(encoding="utf-8"))
    mapped_files, mapped_prefixes = parse_mapping_table(changelog_text)
    clf = Classifier(args.root, mapped_files, mapped_prefixes)

    doc_paths = [args.root / d for d in DOCS] + list(args.check_file)
    report, unclassified_total = [], 0
    for doc in doc_paths:
        if not doc.is_file():
            print(f"ERROR: document not found: {doc}", file=sys.stderr)
            return 2
        text = unicodedata.normalize("NFC", doc.read_text(encoding="utf-8"))
        counts, unclassified = {}, {}
        for lineno, line in enumerate(text.splitlines(), start=1):
            for ref in extract_references(line):
                cls = clf.classify(ref)
                counts[cls] = counts.get(cls, 0) + 1
                if cls == "UNCLASSIFIED":
                    unclassified.setdefault(ref, []).append(lineno)
        unclassified_total += len(unclassified)
        report.append({"document": str(doc.relative_to(args.root))
                       if doc.is_relative_to(args.root) else str(doc),
                       "counts": counts,
                       "unclassified": {k: v[:5] for k, v in unclassified.items()}})

    all_ok = unclassified_total == 0
    out = {"root": str(args.root), "all_ok": all_ok,
           "mapped_old_names": len(mapped_files) + len(mapped_prefixes),
           "documents": report}
    if args.as_json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for r in report:
            status = "OK  " if not r["unclassified"] else "FAIL"
            summary = ", ".join(f"{k}:{v}" for k, v in sorted(r["counts"].items()))
            print(f"[{status}] {r['document']} ({summary or 'no references'})")
            for ref, lines in sorted(r["unclassified"].items()):
                print(f"       - UNCLASSIFIED '{ref}' on line(s) {lines}")
        print(f"\nResult: {'ALL GREEN' if all_ok else 'UNCLASSIFIED REFERENCES FOUND'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
