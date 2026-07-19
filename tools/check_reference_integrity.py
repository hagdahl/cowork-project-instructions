#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_reference_integrity.py — file- and fragment-reference integrity check.

Every file reference in the scanned documents shall be classifiable as one of:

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

In addition, every Markdown link that carries a `#fragment` and targets a
local Markdown file (or the same document) must resolve to an existing heading
fragment in that file (GitHub-style slug, code fences excluded, `-N`
disambiguation for repeats). A dangling fragment is a BROKEN-FRAGMENT failure.
This makes the ADR-020 compatibility shims verifiable: every shim heading links
to its exact canonical fragment in `agent-collaboration-appendix.md`.

Extraction contract: file references are collected ONLY from backtick-quoted
spans and Markdown link targets; fragment references are collected from
Markdown link targets. Prose mentions without backticks are out of scope.

Checked documents: the governance documents (CHANGELOG, DECISIONS, HANDOVER,
ARCHITECTURE, USER_GUIDE), the three canonical standard documents (main,
implementation appendix, collaboration appendix), the two compatibility shims,
and both READMEs (root and public draft).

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
    "cowork-project-instructions.md",
    "cowork-implementation-appendix.md",
    "agent-collaboration-appendix.md",
    "agent-pairing-appendix.md",
    "agent-orchestration-appendix.md",
    "README.md",
    "05_publication/README-public-draft.md",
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
# tree's unused directories, the session outputs folder, rejected ADR
# alternatives, and the generic pipeline/artifact example paths in the main
# document and implementation appendix (pre-classified per S1PLAN3-ADV-1).
EXAMPLE_ALLOWLIST = {
    "requirements.txt", "pyproject.toml", "requirements-dev.txt",
    "requirements.lock", "_interrupt.py", "uninstall.php",
    "LICENSE-CODE",  # created in phase 8 for the public artifact
    "AGENTS.md", "CLAUDE.md",  # generic agent bootstrap instruction filenames (ADR-022, category f)
    "05_logs/", "06_exports/", "worktrees/", "outputs/",
    "03_src/tools/publication/",  # rejected alternative in ADR-015
    # main document generic pipeline/standard-tree example directories:
    "02_data/schema/", "extracts/", "ocr_text/", "summaries/",
    "transcripts/", "logs/", "output/",
    # implementation appendix generic example paths:
    "__pycache__/", "/__pycache__/", "templates/", "docs/best-practices.md",
}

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

FENCE_RE = re.compile(r"^(`{3,}|~{3,})")
ATX_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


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
        target = norm(m.group(1).split("#", 1)[0])  # strip fragment for file check
        if target and not target.startswith(("http://", "https://", "#")) \
           and is_fileish(target):
            refs.append(target)
    return refs


def slugify(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")


def heading_fragments(text: str):
    """GitHub-style unique heading fragments (fence-aware, -N disambiguation)."""
    frags, seen = [], {}
    in_fence, fence_char = False, None
    for line in text.split("\n"):
        st = line.lstrip()
        if FENCE_RE.match(st):
            if not in_fence:
                in_fence, fence_char = True, st[0]
            elif st[0] == fence_char:
                in_fence, fence_char = False, None
            continue
        if in_fence:
            continue
        hm = ATX_RE.match(line)
        if hm:
            f = slugify(hm.group(2).strip())
            if f in seen:
                seen[f] += 1
                f = f"{f}-{seen[f]}"
            else:
                seen[f] = 0
            frags.append(f)
    return set(frags)


def extract_fragment_links(text: str):
    """Yield (target_path_or_'', fragment) for Markdown links carrying a #frag."""
    for m in MDLINK_RE.finditer(text):
        tgt = m.group(1)
        if tgt.startswith(("http://", "https://", "mailto:")):
            continue
        if "#" not in tgt:
            continue
        path, frag = tgt.split("#", 1)
        yield norm(path) if path else "", frag


def parse_mapping_table(changelog_text: str):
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
        self.md_fragments = {}   # basename -> set(fragments); rel-path -> set too
        for p in root.rglob("*"):
            rel = p.relative_to(root).as_posix()
            if rel.startswith(".git/"):
                continue
            self.name_index.setdefault(p.name, []).append(rel)
            if p.is_file() and p.suffix == ".md":
                try:
                    frs = heading_fragments(
                        unicodedata.normalize("NFC", p.read_text(encoding="utf-8")))
                except (OSError, UnicodeDecodeError):
                    continue
                self.md_fragments[rel] = frs
                self.md_fragments.setdefault(p.name, set()).update(frs)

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
        if (self.root / r).exists():
            return "exists"
        if "/" not in r and name in self.name_index:
            return "exists"
        if "." not in name and any(k == name or k.startswith(name + ".")
                                   for k in self.name_index):
            return "exists"
        if any(ref.startswith(p) for p in ARCHIVE_PREFIXES) or \
           ARCHIVE_NAME_RE.match(name):
            return "archive"
        if r in self.mapped_files or name in {m.split("/")[-1] for m in self.mapped_files}:
            return "mapping"
        if any(ref.startswith(p) for p in self.mapped_prefixes):
            return "mapping"
        if ref.endswith("/") and any(p.endswith("/" + ref) for p in self.mapped_prefixes):
            return "mapping"
        if any(ref.startswith(p) for p in LOCAL_ONLY_PREFIXES) or \
           name in LOCAL_ONLY_NAMES or \
           name.endswith((".log", ".tmp", ".bak")) or \
           any(pat.match(name) for pat in LOCAL_ONLY_PATTERNS):
            return "local-only"
        if name in self.name_index:
            return "exists"
        return "UNCLASSIFIED"

    def fragments_for(self, path: str):
        """Fragments for a link target path (rel-path or bare filename), or None."""
        if path in self.md_fragments:
            return self.md_fragments[path]
        base = path.split("/")[-1]
        if base in self.md_fragments:
            return self.md_fragments[base]
        return None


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
    report, unclassified_total, fragment_error_total = [], 0, 0
    for doc in doc_paths:
        if not doc.is_file():
            print(f"ERROR: document not found: {doc}", file=sys.stderr)
            return 2
        text = unicodedata.normalize("NFC", doc.read_text(encoding="utf-8"))
        self_frags = heading_fragments(text)
        counts, unclassified, broken_fragments = {}, {}, {}
        for lineno, line in enumerate(text.splitlines(), start=1):
            for ref in extract_references(line):
                cls = clf.classify(ref)
                counts[cls] = counts.get(cls, 0) + 1
                if cls == "UNCLASSIFIED":
                    unclassified.setdefault(ref, []).append(lineno)
            for path, frag in extract_fragment_links(line):
                target_frags = self_frags if path == "" else clf.fragments_for(path)
                if target_frags is None:
                    continue  # non-local or non-markdown target: file check covers it
                if frag not in target_frags:
                    tgt = f"{path}#{frag}" if path else f"#{frag}"
                    broken_fragments.setdefault(tgt, []).append(lineno)
        unclassified_total += len(unclassified)
        fragment_error_total += len(broken_fragments)
        report.append({"document": str(doc.relative_to(args.root))
                       if doc.is_relative_to(args.root) else str(doc),
                       "counts": counts,
                       "unclassified": {k: v[:5] for k, v in unclassified.items()},
                       "broken_fragments": {k: v[:5] for k, v in broken_fragments.items()}})

    all_ok = unclassified_total == 0 and fragment_error_total == 0
    out = {"root": str(args.root), "all_ok": all_ok,
           "mapped_old_names": len(mapped_files) + len(mapped_prefixes),
           "documents": report}
    if args.as_json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for r in report:
            bad = r["unclassified"] or r["broken_fragments"]
            status = "OK  " if not bad else "FAIL"
            summary = ", ".join(f"{k}:{v}" for k, v in sorted(r["counts"].items()))
            print(f"[{status}] {r['document']} ({summary or 'no references'})")
            for ref, lines in sorted(r["unclassified"].items()):
                print(f"       - UNCLASSIFIED '{ref}' on line(s) {lines}")
            for frag, lines in sorted(r["broken_fragments"].items()):
                print(f"       - BROKEN-FRAGMENT '{frag}' on line(s) {lines}")
        print(f"\nResult: {'ALL GREEN' if all_ok else 'REFERENCE INTEGRITY FAILURES FOUND'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
