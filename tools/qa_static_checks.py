#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa_static_checks.py — mechanical QA checks for the Cowork standard documents.

Automates the mechanically checkable parts of the QA checklist
(see "Quality control of this document" in cowork-project-instructions.md):

  Point 1 (numbering integrity)   : A1-A7 and B1-B14 headings occur exactly
                                    once each, in order, in the main document.
  Point 2 (cross-reference validity): every inline principle reference
                                    (A<n>, B<n>, B12.1, B12.2) in the normative
                                    text of the three canonical documents
                                    (main, implementation appendix, collaboration
                                    appendix) resolves to an existing principle.
                                    The change-log sections are exempt.
  Point 6 (partial, version consistency): the header version marking matches
                                    the newest change-log entry in the main
                                    document.
  Point 8 (partial, version sync) : each descriptive appendix's minor version
                                    equals the main document's minor (ADR-005;
                                    the implementation appendix per ADR-017, the
                                    collaboration appendix per ADR-020, which
                                    consolidated the former pairing (ADR-017) and
                                    orchestration (ADR-019) appendices).
  Shim checks (ADR-020)           : the two former appendix filenames are now
                                    anchor-compatible shims. For each shim: its
                                    version value equals the canonical version;
                                    every heading it preserves links to the exact
                                    canonical fragment recorded in the embedded
                                    manifest; and that fragment exists in the
                                    collaboration appendix. The manifest is the
                                    machine-generated map produced at build time
                                    from the frozen v0.61 appendices; it is the
                                    single source of truth for shim generation and
                                    for this check (a hand-maintained list is not
                                    used).

Design constraints (per the standard itself):
  - Python 3 standard library only (appendix: critical scripts are stdlib-only).
  - Explicit UTF-8 on all file reads (B8).
  - Read-only: never writes to the documents (B12 low-risk).
  - Human summary on stdout; --json for machine-readable output (A4:
    comparable between runs). Exit code 0 = all green, 1 = failures,
    2 = usage/environment error.

Usage:
  python qa_static_checks.py [--root <project-root>] [--json]

The project root defaults to the nearest ancestor of the script's directory
that contains the three canonical documents (works in the maintenance layout
03_src/tools/ and in the public-repo layout tools/). Use --root when checking
copies elsewhere.
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

MAIN_DOC = "cowork-project-instructions.md"
APPENDIX_DOC = "cowork-implementation-appendix.md"
COLLABORATION_DOC = "agent-collaboration-appendix.md"
CANONICAL_DOCS = (MAIN_DOC, APPENDIX_DOC, COLLABORATION_DOC)

# The two former appendix filenames are now anchor-compatible shims (ADR-020).
# SHIM_MANIFEST is the machine-generated old-heading -> canonical-fragment map
# produced at build time from the frozen v0.61 appendices (single source of
# truth for both shim generation and this check).
PAIRING_SHIM = "agent-pairing-appendix.md"
ORCHESTRATION_SHIM = "agent-orchestration-appendix.md"
SHIM_MANIFEST = {
    "agent-pairing-appendix.md": [
        ("cowork--agent-pairing-appendix-role-based-multi-agent-collaboration", "pairing", 1),
        ("what-this-appendix-is", "pairing--what-this-appendix-is", 2),
        ("what-this-appendix-is-not", "pairing--what-this-appendix-is-not", 2),
        ("core-principle", "pairing--core-principle", 2),
        ("minimal-role-model", "pairing--minimal-role-model", 2),
        ("human-owner", "human-owner", 3),
        ("implementer", "implementer", 3),
        ("reviewer", "reviewer", 3),
        ("optional-roles", "optional-roles", 3),
        ("role-assignment", "pairing--role-assignment", 2),
        ("collaboration-modes", "pairing--collaboration-modes", 2),
        ("mode-1--interactive-pairing", "mode-1--interactive-pairing", 3),
        ("mode-2--asynchronous-implementation-and-review", "mode-2--asynchronous-implementation-and-review", 3),
        ("mode-3--parallel-bounded-work", "mode-3--parallel-bounded-work", 3),
        ("mode-4--specialist-consultation", "mode-4--specialist-consultation", 3),
        ("environment-neutral-workspace-model", "pairing--environment-neutral-workspace-model", 2),
        ("branch-convention", "pairing--branch-convention", 2),
        ("repository-structure", "pairing--repository-structure", 2),
        ("task-contract", "pairing--task-contract", 2),
        ("standing-authorization-for-recurring-and-asynchronous-role-work", "pairing--standing-authorization-for-recurring-and-asynchronous-role-work", 2),
        ("standard-work-cycle", "pairing--standard-work-cycle", 2),
        ("1-frame", "1-frame", 3),
        ("2-implement", "2-implement", 3),
        ("3-handover", "3-handover", 3),
        ("4-review", "4-review", 3),
        ("5-correct", "5-correct", 3),
        ("6-integrate", "6-integrate", 3),
        ("handover-template", "pairing--handover-template", 2),
        ("review-template", "pairing--review-template", 2),
        ("split-surface-review-reporting-public-verdict-private-evidence", "pairing--split-surface-review-reporting-public-verdict-private-evidence", 2),
        ("public-repository-boundary-and-safety-gates", "pairing--public-repository-boundary-and-safety-gates", 2),
        ("conflict-and-disagreement-protocol", "pairing--conflict-and-disagreement-protocol", 2),
        ("role-rotation-and-review-independence", "pairing--role-rotation-and-review-independence", 2),
        ("degraded-modes", "pairing--degraded-modes", 2),
        ("minimum-definition-of-done-for-paired-work", "pairing--minimum-definition-of-done-for-paired-work", 2),
        ("anti-patterns", "pairing--anti-patterns", 2),
        ("change-log-for-this-appendix", "change-log-for-this-appendix", 1),
    ],
    "agent-orchestration-appendix.md": [
        ("cowork--agent-orchestration-appendix-programmatic-sub-agent-workflows", "orchestration", 1),
        ("what-this-appendix-is", "orchestration--what-this-appendix-is", 2),
        ("what-this-appendix-is-not", "orchestration--what-this-appendix-is-not", 2),
        ("relation-to-the-agent-pairing-appendix", "orchestration--relation-to-the-agent-pairing-appendix", 2),
        ("core-principle", "orchestration--core-principle", 2),
        ("the-pattern", "orchestration--the-pattern", 2),
        ("phase-1--fan-out", "phase-1--fan-out", 3),
        ("phase-2--loop", "phase-2--loop", 3),
        ("phase-3--verify", "phase-3--verify", 3),
        ("phase-4--compose", "phase-4--compose", 3),
        ("operating-principles", "orchestration--operating-principles", 2),
        ("human-gate-and-integration", "orchestration--human-gate-and-integration", 2),
        ("degraded-modes", "orchestration--degraded-modes", 2),
        ("anti-patterns", "orchestration--anti-patterns", 2),
        ("change-log-for-this-appendix", "change-log-for-this-appendix", 1),
    ],
}
SHIM_DOCS = (PAIRING_SHIM, ORCHESTRATION_SHIM)

# Collaboration family structure (ADR-020 consolidation + ADR-021 coordination).
# Manifest-independent structural predicate: the canonical document has exactly
# these top-level parts, once each and in order, and the Coordination part
# (ADR-021) carries exactly this ordered level-2 heading inventory. It does not
# touch SHIM_MANIFEST (coordination is new content with no legacy anchors).
COLLAB_PARTS = ["Pairing", "Orchestration", "Coordination", "Change log for this appendix"]
COORDINATION_HEADINGS = [
    "Coordination — What this part is",
    "Coordination — What this part is not",
    "Coordination — Relation to the pairing and orchestration parts",
    "Coordination — Core principle",
    "Coordination — Topology and the shared artifact space",
    "Coordination — Producer identity and publication class",
    "Coordination — Two-surface state and the single-writer index",
    "Coordination — Action-prompt versioning",
    "Coordination — Declared ingress inventory and request→response binding",
    "Coordination — Authorization envelope",
    "Coordination — Cross-agent fact provenance",
    "Coordination — Pre-execution review of a shared action prompt",
    "Coordination — Degraded transport",
    "Coordination — Retention",
    "Coordination — Anti-patterns",
]

EXPECTED_A = [f"A{i}" for i in range(1, 8)]      # A1-A7
EXPECTED_B = [f"B{i}" for i in range(1, 15)]     # B1-B14
VALID_REFS = set(EXPECTED_A) | set(EXPECTED_B) | {"B12.1", "B12.2"}

HEADING_RE = re.compile(r"^##\s+([AB]\d{1,2})\.\s", re.MULTILINE)
REF_RE = re.compile(r"\b([AB]\d{1,2}(?:\.\d)?)\b")
VERSION_HEADER_RE = re.compile(r"^>\s*Version\s+(\d+\.\d+(?:\.\d+)?)\s*$", re.MULTILINE)
CHANGELOG_ENTRY_RE = re.compile(r"^\*\*v(\d+\.\d+(?:\.\d+)?)\*\*", re.MULTILINE)
CHANGELOG_SPLIT_RE = re.compile(r"^#\s+Change log", re.MULTILINE | re.IGNORECASE)
FENCE_RE = re.compile(r"^(`{3,}|~{3,})")
ATX_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


def read_doc(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return unicodedata.normalize("NFC", text)


def normative_part(text: str) -> str:
    """Return the document text up to (excluding) its change-log section."""
    m = CHANGELOG_SPLIT_RE.search(text)
    return text[: m.start()] if m else text


def slugify(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    return s.replace(" ", "-")


def iter_headings(text: str):
    """Yield (level, text, line_index) for ATX headings outside code fences."""
    in_fence = False
    fence_char = None
    for i, line in enumerate(text.split("\n")):
        st = line.lstrip()
        fm = FENCE_RE.match(st)
        if fm:
            if not in_fence:
                in_fence = True
                fence_char = st[0]
            elif st[0] == fence_char:
                in_fence = False
                fence_char = None
            continue
        if in_fence:
            continue
        hm = ATX_RE.match(line)
        if hm:
            yield len(hm.group(1)), hm.group(2).strip(), i


def fragment_set(text: str):
    """GitHub-style unique heading fragments (with -N disambiguation) for a doc."""
    frags, seen = [], {}
    for _lvl, htext, _i in iter_headings(text):
        f = slugify(htext)
        if f in seen:
            seen[f] += 1
            f = f"{f}-{seen[f]}"
        else:
            seen[f] = 0
        frags.append(f)
    return frags


def check_point1_numbering(main_text: str) -> dict:
    found = HEADING_RE.findall(normative_part(main_text))
    errors = []
    for expected in (EXPECTED_A, EXPECTED_B):
        seq = [h for h in found if h[0] == expected[0][0]]
        missing = [h for h in expected if h not in seq]
        duplicates = sorted({h for h in seq if seq.count(h) > 1})
        unexpected = [h for h in seq if h not in expected]
        in_order = [h for h in seq if h in expected] == [h for h in expected if h in seq]
        if missing:
            errors.append(f"missing headings: {', '.join(missing)}")
        if duplicates:
            errors.append(f"duplicated headings: {', '.join(duplicates)}")
        if unexpected:
            errors.append(f"unexpected headings: {', '.join(unexpected)}")
        if not in_order:
            errors.append(f"headings out of order in the {expected[0][0]}-series")
    return {"check": "point1_numbering_integrity", "ok": not errors,
            "found": found, "errors": errors}


def check_point2_crossrefs(name: str, text: str) -> dict:
    body = normative_part(text)
    bad = {}
    for lineno, line in enumerate(body.splitlines(), start=1):
        for ref in REF_RE.findall(line):
            if ref not in VALID_REFS:
                bad.setdefault(ref, []).append(lineno)
    errors = [f"{name}: unresolved reference '{r}' on line(s) {v[:5]}"
              for r, v in sorted(bad.items())]
    return {"check": f"point2_crossrefs_{name}", "ok": not errors, "errors": errors}


def extract_header_version(name: str, text: str) -> tuple:
    m = VERSION_HEADER_RE.search(text[:2000])
    return (m.group(1) if m else None,
            [] if m else [f"{name}: no '> Version N.NN' marking found in header"])


def check_point6_version_consistency(main_text: str, header_version: str) -> dict:
    errors = []
    m = CHANGELOG_ENTRY_RE.search(main_text)
    newest = m.group(1) if m else None
    if newest is None:
        errors.append("main document: no '**vN.NN**' change-log entry found")
    elif header_version and newest != header_version:
        errors.append(f"main document: header version {header_version} != newest "
                      f"change-log entry v{newest}")
    return {"check": "point6_version_consistency", "ok": not errors,
            "header_version": header_version, "newest_changelog_entry": newest,
            "errors": errors}


def check_point8_version_sync(main_version: str, appendix_version: str,
                              label: str = "appendix", suffix: str = "") -> dict:
    errors = []
    if main_version and appendix_version:
        main_minor = ".".join(main_version.split(".")[:2])
        if appendix_version != main_minor:
            errors.append(f"{label} version {appendix_version} != main document "
                          f"minor {main_minor} (ADR-005)")
    return {"check": "point8_version_sync" + suffix, "ok": not errors,
            "main_version": main_version, "appendix_version": appendix_version,
            "errors": errors}


def check_collaboration_structure(collaboration_text: str) -> dict:
    """Manifest-independent structural predicate for the collaboration family.

    Asserts the canonical document has exactly the expected top-level parts, once
    each and in order, and that the Coordination part (ADR-021) carries exactly the
    required level-2 heading inventory, once each, correctly prefixed and in order.
    An unprefixed, renamed, missing, duplicated or reordered Coordination heading
    makes coord_l2 differ from the frozen inventory and is reported.
    """
    errors = []
    heads = [(lvl, htext) for lvl, htext, _i in iter_headings(collaboration_text)]
    # Validate the ACTUAL level-1 family-part sequence, not one pre-filtered to
    # expected names (S2M2-BF-3): the first level-1 heading is the appendix
    # title/preamble; every level-1 heading after it must be exactly COLLAB_PARTS,
    # once each and in order. Any unexpected top-level part fails.
    level1 = [t for lvl, t in heads if lvl == 1]
    parts = level1[1:] if level1 else []
    if not level1:
        errors.append("no level-1 headings found")
    if parts != COLLAB_PARTS:
        missing = [p for p in COLLAB_PARTS if p not in parts]
        extra = [p for p in parts if p not in COLLAB_PARTS]
        dups = sorted({p for p in parts if parts.count(p) > 1})
        if missing:
            errors.append(f"missing top-level part(s): {missing}")
        if extra:
            errors.append(f"unexpected top-level part(s): {extra}")
        if dups:
            errors.append(f"duplicated top-level part(s): {dups}")
        if not (missing or extra or dups):
            errors.append(f"top-level parts out of order: {parts}")
    start = next((k for k, (lvl, t) in enumerate(heads)
                  if lvl == 1 and t == "Coordination"), None)
    if start is None:
        errors.append("no '# Coordination' top-level part found")
    else:
        end = next((k for k in range(start + 1, len(heads)) if heads[k][0] == 1), len(heads))
        coord_l2 = [t for lvl, t in heads[start + 1:end] if lvl == 2]
        if coord_l2 != COORDINATION_HEADINGS:
            missing = [h for h in COORDINATION_HEADINGS if h not in coord_l2]
            extra = [h for h in coord_l2 if h not in COORDINATION_HEADINGS]
            dups = sorted({h for h in coord_l2 if coord_l2.count(h) > 1})
            if missing:
                errors.append(f"Coordination missing/renamed required heading(s): {missing[:3]}")
            if extra:
                errors.append(f"Coordination unexpected/unprefixed heading(s): {extra[:3]}")
            if dups:
                errors.append(f"Coordination duplicated heading(s): {dups[:3]}")
            if not (missing or extra or dups):
                errors.append("Coordination headings present but out of order")
    return {"check": "collaboration_structure", "ok": not errors, "errors": errors}


def shim_pairs(shim_text: str):
    """Return ordered (heading_fragment, canonical target, heading level) triples.

    The canonical target is the first link into COLLABORATION_DOC#fragment that
    appears after a heading and before the next heading.
    """
    lines = shim_text.split("\n")
    link_re = re.compile(r"\]\(" + re.escape(COLLABORATION_DOC) + r"#([\w\-]+)\)")
    heads = [(i, slugify(htext), lvl) for lvl, htext, i in iter_headings(shim_text)]
    pairs = []
    for k, (i, frag, lvl) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        target = None
        for j in range(i, end):
            mm = link_re.search(lines[j])
            if mm:
                target = mm.group(1)
                break
        pairs.append((frag, target, lvl))
    return pairs


def check_shim(name: str, shim_text: str, shim_version: str,
               canonical_version: str, canonical_frags: set) -> dict:
    errors = []
    expected = [tuple(p) for p in SHIM_MANIFEST[name]]  # (old_frag, canonical_frag, level)
    if shim_version and canonical_version and shim_version != canonical_version:
        errors.append(f"{name}: shim version {shim_version} != canonical "
                      f"version {canonical_version}")
    got = shim_pairs(shim_text)  # (frag, target, level) in document order
    missing_target = [f for f, t, _l in got if t is None]
    if missing_target:
        errors.append(f"{name}: headings with no canonical link: "
                      f"{', '.join(missing_target[:5])}")
    dangling = sorted({t for _f, t, _l in got if t and t not in canonical_frags})
    if dangling:
        errors.append(f"{name}: canonical target(s) absent from "
                      f"{COLLABORATION_DOC}: {', '.join(dangling[:5])}")
    # Ordered, level-aware comparison against the manifest (S1-M2-ADV-1):
    # every heading must be reproduced at its original level and in order.
    if got != expected:
        for k in range(max(len(got), len(expected))):
            g = got[k] if k < len(got) else None
            e = expected[k] if k < len(expected) else None
            if g != e:
                errors.append(f"{name}: manifest mismatch at position {k}: "
                              f"shim {g} != manifest {e}")
                break
        gs = {(f, t) for f, t, _l in got}
        es = {(o, c) for o, c, _l in expected}
        miss = sorted(es - gs)
        extra = sorted(gs - es)
        if miss:
            errors.append(f"{name}: manifest anchors missing from shim: "
                          f"{'; '.join(f'{o}->{c}' for o, c in miss[:5])}")
        if extra:
            errors.append(f"{name}: shim anchors not in manifest: "
                          f"{'; '.join(f'{o}->{c}' for o, c in extra[:5])}")
    return {"check": f"shim_{name}", "ok": not errors,
            "anchors": len(expected), "errors": errors}


# ---------------------------------------------------------------------------
# #20 end-of-file marker sentinel — governed machine-consumed artifact set
# (v0.63 Sub-stage A; adoption ADR in 00_admin/DECISIONS.md. Main document:
# B3 "End-of-file marker sentinel on governed machine-consumed records".)
#
# Surface 1 (self-describing classifier, never path-only): top-level *.md on
# the three local intake surfaces. Membership is decided per file by its own
# head: a governed document_type in GOVERNED_DOCUMENT_TYPES AND a front-matter
# `created` date on/after EOF_ADOPTION_BOUNDARY. Six-branch total partition in
# fixed evaluation order — unclassifiable / deposit / pre_adoption / governed /
# baseline_exempt / invalid_metadata; every scanned file lands in exactly one
# branch, and the per-branch counts are summed against the scanned total every
# run (an unaccounted file is itself a failure). Third-party and pre-adoption
# material is never edited, never marker-retrofitted and never silently
# skipped: it is counted, and an unclassifiable candidate is a warning that
# names the file — not a pass, not a hard failure on material this project
# must not edit.
#
# Surface 2 (governed by path — tracked, publicly enumerable): top-level *.md
# under 04_tests/fixtures/ minus the exact entries of eof_marker_exempt.txt.
# That tracked list may only ever contain tracked fixture repository paths —
# any other shape of entry is itself a failure (publication boundary: no
# local-only filename on a tracked surface). behaviour/ is excluded by design;
# it intentionally contains invalid inputs.
#
# The baseline sidecar (02_data/eof_marker_baseline.local — local-only, never
# tracked, never published) freezes the owner-approved adoption snapshot for
# governed-class records with no parseable `created`: one entry per line,
# `<relative path> <byte count> <sha256>`, nothing else; a parse failure or a
# duplicate entry fails the whole run closed. Every run recomputes the
# sidecar's own SHA-256 and compares it to the LAST anchor line recorded in
# 00_admin/DECISIONS.md (`EOF-BASELINE-SIDECAR-SHA256: <hex64>`); a mismatch,
# or a missing anchor while the sidecar exists, fails closed before any
# exemption is honoured. Extension requires a new logged Human-Owner decision
# that re-records the digest in a successor ADR entry. A name-only match is
# insufficient by construction: branch 5 requires path, byte count and
# receiver-read SHA-256 all equal to one frozen entry.
#
# Truncation-robustness: classification reads the file head, the marker sits
# at the tail, so tail truncation cannot declassify a governed record — the
# check cannot be defeated by the failure mode it exists to detect; a
# truncation that destroys the front matter itself yields an unclassifiable
# warning. The marker is a sentinel, not integrity: it complements, never
# replaces, receiver-recomputed digests.
# ---------------------------------------------------------------------------

GOVERNED_DOCUMENT_TYPES = {
    "change_plan", "reviewer_prompt", "reviewer_response", "handover_prompt",
    "validation_record", "lessons_entry", "qa_report_project",
}  # governed project-authored record vocabulary; additions require an ADR
EOF_ADOPTION_BOUNDARY = "2026-07-20"  # adoption-date constant, set at the Sub-stage-A build
EOF_SCAN_SURFACES = ("02_data/incoming_lessons", "02_data/incoming_proposals",
                     "02_data/incoming_qa")
EOF_FIXTURE_SURFACE = "04_tests/fixtures"
EOF_EXEMPT_LIST = "03_src/tools/eof_marker_exempt.txt"
EOF_SIDECAR = "02_data/eof_marker_baseline.local"
EOF_ADR_DOC = "00_admin/DECISIONS.md"
EOF_SIDECAR_ANCHOR_RE = re.compile(
    r"^EOF-BASELINE-SIDECAR-SHA256:\s*([0-9A-Fa-f]{64})\s*$", re.MULTILINE)
_EOF_FM_KEY_RE = re.compile(r"^(document_type|created):\s*(.*?)\s*$")
_EOF_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Explicit full-scalar datetime grammar (PV63ABUILD2-BF-1): dashed calendar
# date, the ISO-8601 'T' separator, a full HH:MM:SS time (optional
# fractional seconds), and an optional 'Z' or +/-HH:MM zone — NOTHING else.
# The grammar gate runs BEFORE the semantic parser, so the standard
# library's lenient separator/compact/week-date acceptance cannot widen the
# governed contract; extending the allowed forms is a deliberate ADR-level
# change, never an accident of the parser.
_EOF_DATETIME_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?"
    r"(?:Z|[+-]\d{2}:\d{2})?$")
_EOF_HEAD_WINDOW = 4096  # bounded head window: classification never reads the tail
_EOF_EXEMPT_ENTRY_RE = re.compile(r"^04_tests/fixtures/[A-Za-z0-9._-]+\.md$")
_EOF_SIDECAR_LINE_RE = re.compile(r"^(\S+) (\d+) ([0-9A-Fa-f]{64})$")


def eof_marker_line(filename: str) -> str:
    """The exact byte grammar of the #20 end-of-file marker for a filename."""
    return f"<!-- END-OF-FILE: {filename} -->"


def _eof_head_fields(data: bytes):
    """Classify a file head: ('fm'|'none'|'damaged', {document_type, created}).

    'fm'      — a front-matter block opened with '---' and closed with '---';
    'none'    — no front-matter block at all (first line is not '---');
    'damaged' — undecodable bytes inside the head itself, or a block opened
                but never closed within the head window (truncation into the
                front matter itself).
    Only a bounded head window is decoded (PV63ABUILD1-BF-1): the tail is
    never required to decode, so a truncated or invalid byte at EOF — the
    exact failure mode the sentinel exists to detect — cannot demote a
    governed record to a warning-only class; the record keeps its governed
    classification and fails the marker check instead. A decode error at the
    window edge (a multi-byte character split by the window or by tail
    truncation) is resolved by decoding the valid prefix; a decode error
    deeper inside the head means the head itself is damaged.
    """
    head = data[:_EOF_HEAD_WINDOW]
    try:
        text = head.decode("utf-8")
    except UnicodeDecodeError as exc:
        if exc.start >= len(head) - 3:
            text = head[:exc.start].decode("utf-8")
        else:
            return "damaged", {}
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return "none", {}
    fields = {}
    for line in lines[1:200]:
        if line.strip() == "---":
            return "fm", fields
        m = _EOF_FM_KEY_RE.match(line)
        if m:
            v = m.group(2)
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            fields[m.group(1)] = v
    return "damaged", {}


def _eof_parse_date(value):
    """Parse a front-matter created value as a COMPLETE scalar; None if invalid.

    Allowed forms (PV63ABUILD1-BF-2 + PV63ABUILD2-BF-1): a plain dashed ISO
    date `YYYY-MM-DD`, or a full ISO-8601 datetime with the `T` separator,
    a complete `HH:MM:SS` time (optional fractional seconds) and an
    optional `Z`/`+HH:MM`/`-HH:MM` zone. The scalar must match the
    explicit grammar in full BEFORE the semantic parser runs — compact
    dates, week dates, arbitrary separators, trailing text and impossible
    time components all fail closed as invalid_metadata rather than
    entering a governed lifecycle date.

    The scalar is validated exactly as received from the front-matter field
    extractor (PV63ABUILD3-BF-1): formatting whitespace around an UNQUOTED
    value is consumed by the extractor's line grammar, but whitespace inside
    a QUOTED scalar is part of the value and must fail the grammar here —
    no trimming happens in this function.
    """
    import datetime as _dt
    v = value or ""
    if not v:
        return None
    if _EOF_DATE_ONLY_RE.match(v):
        try:
            return _dt.date.fromisoformat(v)
        except ValueError:
            return None
    if not _EOF_DATETIME_RE.match(v):
        return None
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    try:
        return _dt.datetime.fromisoformat(v).date()
    except ValueError:
        return None


def _eof_marker_ok(data: bytes, filename: str) -> bool:
    """True iff the file ends with its exact marker line plus one final LF."""
    marker = eof_marker_line(filename).encode("utf-8")
    if not data.endswith(marker + b"\n"):
        return False
    head = data[:-(len(marker) + 1)]
    return head == b"" or head.endswith(b"\n")


def _eof_load_sidecar(root: Path):
    """Load the baseline sidecar: (entries, parse_errors, digest_or_None)."""
    import hashlib
    p = root / EOF_SIDECAR
    if not p.is_file():
        return {}, [], None
    raw = p.read_bytes()
    digest = hashlib.sha256(raw).hexdigest().upper()
    entries, errors = {}, []
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return {}, ["sidecar is not valid UTF-8 (fail closed)"], digest
    for i, line in enumerate(lines, 1):
        m = _EOF_SIDECAR_LINE_RE.match(line)
        if not m:
            errors.append(f"sidecar line {i}: parse failure (fail closed)")
            continue
        rel, nbytes, hexd = m.group(1), int(m.group(2)), m.group(3).upper()
        if rel in entries:
            errors.append(f"sidecar line {i}: duplicate/conflicting entry for {rel} (fail closed)")
            continue
        entries[rel] = (nbytes, hexd)
    return entries, errors, digest


def check_eof_marker_sentinel(root: Path) -> dict:
    """#20 sentinel: six-branch classifier + totality + fixture surface."""
    import hashlib
    errors, warnings = [], []
    counts = {"unclassifiable": 0, "deposit": 0, "pre_adoption": 0,
              "governed": 0, "baseline_exempt": 0, "invalid_metadata": 0}
    boundary = _eof_parse_date(EOF_ADOPTION_BOUNDARY)
    sidecar_entries, sidecar_errors, sidecar_digest = _eof_load_sidecar(root)
    errors += sidecar_errors
    sidecar_ok = not sidecar_errors
    if sidecar_digest is not None:
        adr_path = root / EOF_ADR_DOC
        anchors = (EOF_SIDECAR_ANCHOR_RE.findall(read_doc(adr_path))
                   if adr_path.is_file() else [])
        if not anchors:
            errors.append("sidecar present but no EOF-BASELINE-SIDECAR-SHA256 "
                          "anchor found in the decision log (fail closed)")
            sidecar_ok = False
        elif anchors[-1].upper() != sidecar_digest:
            errors.append("sidecar digest does not match the ADR-anchored value "
                          "(fail closed: unapproved edit, added path or tamper)")
            sidecar_ok = False
    if not sidecar_ok:
        sidecar_entries = {}  # no exemption is honoured on a failed-closed sidecar
    scanned = 0
    for surface in EOF_SCAN_SURFACES:
        d = root / surface
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.md")):
            if not p.is_file():
                continue
            scanned += 1
            rel = f"{surface}/{p.name}"
            try:
                data = p.read_bytes()
            except OSError:
                counts["unclassifiable"] += 1
                warnings.append(f"unclassifiable (unreadable): {rel}")
                continue
            kind, fields = _eof_head_fields(data)
            if kind == "damaged":
                counts["unclassifiable"] += 1
                warnings.append(f"unclassifiable (damaged front matter): {rel}")
                continue
            doc_type = fields.get("document_type")
            if kind == "none" or doc_type not in GOVERNED_DOCUMENT_TYPES:
                counts["deposit"] += 1
                continue
            created = _eof_parse_date(fields.get("created"))
            if created is not None and created < boundary:
                counts["pre_adoption"] += 1
                continue
            if created is not None:
                counts["governed"] += 1
                if not _eof_marker_ok(data, p.name):
                    errors.append(f"governed record fails the end-of-file "
                                  f"marker check: {rel}")
                continue
            entry = sidecar_entries.get(rel)
            if entry is not None and len(data) == entry[0] and \
                    hashlib.sha256(data).hexdigest().upper() == entry[1]:
                counts["baseline_exempt"] += 1
                continue
            counts["invalid_metadata"] += 1
            errors.append(f"governed-class record with missing/invalid created "
                          f"and no exact baseline match: {rel} (fail closed)")
    if sum(counts.values()) != scanned:
        errors.append(f"totality failure: {sum(counts.values())} classified "
                      f"!= {scanned} scanned")
    exempt, fixture_checked = [], 0
    exempt_path = root / EOF_EXEMPT_LIST
    if exempt_path.is_file():
        for i, line in enumerate(read_doc(exempt_path).splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if not _EOF_EXEMPT_ENTRY_RE.match(line):
                errors.append(f"eof_marker_exempt.txt line {i}: not a tracked "
                              f"fixture repository path (publication boundary)")
                continue
            if not (root / line).is_file():
                errors.append(f"eof_marker_exempt.txt line {i}: entry does not "
                              f"exist: {line}")
                continue
            exempt.append(line)
    fixture_dir = root / EOF_FIXTURE_SURFACE
    if fixture_dir.is_dir():
        for p in sorted(fixture_dir.glob("*.md")):
            rel = f"{EOF_FIXTURE_SURFACE}/{p.name}"
            if rel in exempt:
                continue
            fixture_checked += 1
            if not _eof_marker_ok(p.read_bytes(), p.name):
                errors.append(f"tracked fixture fails the end-of-file marker "
                              f"check: {rel}")
    report = ("scanned {} on the local intake surfaces: ".format(scanned)
              + ", ".join(f"{k}={v}" for k, v in counts.items())
              + f"; fixtures marker-checked {fixture_checked} "
                f"(exempt {len(exempt)})")
    return {"check": "eof_marker_sentinel", "ok": not errors, "errors": errors,
            "warnings": warnings, "report": report, "counts": counts,
            "scanned": scanned}


def default_root() -> Path:
    """Nearest ancestor of the script's directory containing the canonical docs."""
    here = Path(__file__).resolve().parent
    for candidate in (here, *here.parents):
        if all((candidate / d).is_file() for d in CANONICAL_DOCS):
            return candidate
    return here.parent.parent  # maintenance-layout fallback; --root overrides


def main(argv=None) -> int:
    # Emit a deterministic UTF-8 byte stream on every platform (B8): when stdout is
    # a pipe, Windows defaults to the locale codepage (cp1252), so non-ASCII JSON
    # diagnostics (e.g. em-dashes in quoted headings) would break a UTF-8 consumer
    # such as the mutation harness. Guard stdout objects without reconfigure().
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=default_root(),
                        help="project root containing the canonical documents")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="emit machine-readable JSON instead of the summary")
    args = parser.parse_args(argv)

    main_path = args.root / MAIN_DOC
    appendix_path = args.root / APPENDIX_DOC
    collaboration_path = args.root / COLLABORATION_DOC
    shim_paths = {s: args.root / s for s in SHIM_DOCS}
    for p in (main_path, appendix_path, collaboration_path, *shim_paths.values()):
        if not p.is_file():
            print(f"ERROR: document not found: {p}", file=sys.stderr)
            return 2

    main_text = read_doc(main_path)
    appendix_text = read_doc(appendix_path)
    collaboration_text = read_doc(collaboration_path)
    shim_texts = {s: read_doc(p) for s, p in shim_paths.items()}

    main_version, main_hdr_errors = extract_header_version("main", main_text)
    appendix_version, app_hdr_errors = extract_header_version("appendix", appendix_text)
    collaboration_version, collab_hdr_errors = extract_header_version("collaboration", collaboration_text)
    shim_versions, shim_hdr_errors = {}, []
    for s in SHIM_DOCS:
        v, e = extract_header_version(s, shim_texts[s])
        shim_versions[s] = v
        shim_hdr_errors += e

    canonical_frags = set(fragment_set(collaboration_text))

    results = [
        check_point1_numbering(main_text),
        check_point2_crossrefs("main", main_text),
        check_point2_crossrefs("appendix", appendix_text),
        check_point2_crossrefs("collaboration", collaboration_text),
        check_point6_version_consistency(main_text, main_version),
        check_point8_version_sync(main_version, appendix_version),
        check_point8_version_sync(main_version, collaboration_version,
                                  label="collaboration appendix", suffix="_collaboration"),
        check_collaboration_structure(collaboration_text),
        check_shim(PAIRING_SHIM, shim_texts[PAIRING_SHIM], shim_versions[PAIRING_SHIM],
                   collaboration_version, canonical_frags),
        check_shim(ORCHESTRATION_SHIM, shim_texts[ORCHESTRATION_SHIM],
                   shim_versions[ORCHESTRATION_SHIM], collaboration_version, canonical_frags),
        check_eof_marker_sentinel(args.root),
    ]
    hdr_errors = main_hdr_errors + app_hdr_errors + collab_hdr_errors + shim_hdr_errors
    if hdr_errors:
        results.append({"check": "header_version_markings", "ok": False,
                        "errors": hdr_errors})

    all_ok = all(r["ok"] for r in results)
    report = {"root": str(args.root), "main_version": main_version,
              "appendix_version": appendix_version,
              "collaboration_version": collaboration_version,
              "shim_versions": shim_versions,
              "all_ok": all_ok, "results": results}

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for r in results:
            status = "OK  " if r["ok"] else "FAIL"
            print(f"[{status}] {r['check']}")
            if r.get("report"):
                print(f"       {r['report']}")
            for w in r.get("warnings", []):
                print(f"       ! warning: {w}")
            for e in r.get("errors", []):
                print(f"       - {e}")
        shim_summary = ", ".join(f"{s} v{shim_versions[s]}" for s in SHIM_DOCS)
        print(f"\nResult: {'ALL GREEN' if all_ok else 'FAILURES FOUND'} "
              f"(main v{main_version}, implementation v{appendix_version}, "
              f"collaboration v{collaboration_version}; shims: {shim_summary})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
