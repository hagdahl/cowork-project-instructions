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
            for e in r.get("errors", []):
                print(f"       - {e}")
        shim_summary = ", ".join(f"{s} v{shim_versions[s]}" for s in SHIM_DOCS)
        print(f"\nResult: {'ALL GREEN' if all_ok else 'FAILURES FOUND'} "
              f"(main v{main_version}, implementation v{appendix_version}, "
              f"collaboration v{collaboration_version}; shims: {shim_summary})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
