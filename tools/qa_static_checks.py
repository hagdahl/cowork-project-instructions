#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qa_static_checks.py — mechanical QA checks for the Cowork standard documents.

Automates the mechanically checkable parts of the QA checklist
(see "Quality control of this document" in cowork-project-instructions.md):

  Point 1 (numbering integrity)   : A1-A7 and B1-B14 headings occur exactly
                                    once each, in order, in the main document.
  Point 2 (cross-reference validity): every inline principle reference
                                    (A<n>, B<n>, B12.1, B12.2) in the normative
                                    text of all four documents resolves to an
                                    existing principle. The change-log sections
                                    are exempt: historical entries may quote
                                    numbering from external proposal documents
                                    (e.g. "B15/B16 proposals" in the v0.41 entry).
  Point 6 (partial, version consistency): the header version marking matches
                                    the newest change-log entry in the main
                                    document.
  Point 8 (partial, version sync) : each descriptive appendix's minor version
                                    equals the main document's minor (ADR-005;
                                    extended to the pairing appendix by ADR-017
                                    and to the orchestration appendix by ADR-019).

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
that contains all four documents (works in the maintenance layout 03_src/tools/
and in the public-repo layout tools/). This code-position derivation is
deliberate and acceptable per B13 because it locates project-internal *logic*
files, not writable pipeline data. Use --root when checking copies elsewhere.
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

MAIN_DOC = "cowork-project-instructions.md"
APPENDIX_DOC = "cowork-implementation-appendix.md"
PAIRING_DOC = "agent-pairing-appendix.md"
ORCHESTRATION_DOC = "agent-orchestration-appendix.md"

EXPECTED_A = [f"A{i}" for i in range(1, 8)]      # A1-A7
EXPECTED_B = [f"B{i}" for i in range(1, 15)]     # B1-B14
VALID_REFS = set(EXPECTED_A) | set(EXPECTED_B) | {"B12.1", "B12.2"}

HEADING_RE = re.compile(r"^##\s+([AB]\d{1,2})\.\s", re.MULTILINE)
REF_RE = re.compile(r"\b([AB]\d{1,2}(?:\.\d)?)\b")
VERSION_HEADER_RE = re.compile(r"^>\s*Version\s+(\d+\.\d+(?:\.\d+)?)\s*$", re.MULTILINE)
CHANGELOG_ENTRY_RE = re.compile(r"^\*\*v(\d+\.\d+(?:\.\d+)?)\*\*", re.MULTILINE)
# The change-log section of each document is exempt from point 2 (see module
# docstring). Both documents use a level-1 heading beginning "# Change log".
CHANGELOG_SPLIT_RE = re.compile(r"^#\s+Change log", re.MULTILINE | re.IGNORECASE)


def read_doc(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    # NFC-normalize so heading/reference matching is stable regardless of how
    # the editor encoded composed characters (B8 encoding discipline).
    return unicodedata.normalize("NFC", text)


def normative_part(text: str) -> str:
    """Return the document text up to (excluding) its change-log section."""
    m = CHANGELOG_SPLIT_RE.search(text)
    return text[: m.start()] if m else text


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


def default_root() -> Path:
    """Nearest ancestor of the script's directory containing all four documents."""
    here = Path(__file__).resolve().parent
    for candidate in (here, *here.parents):
        if all((candidate / d).is_file()
               for d in (MAIN_DOC, APPENDIX_DOC, PAIRING_DOC, ORCHESTRATION_DOC)):
            return candidate
    return here.parent.parent  # maintenance-layout fallback; --root overrides


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=default_root(),
                        help="project root containing the four documents")
    parser.add_argument("--json", action="store_true", dest="as_json",
                        help="emit machine-readable JSON instead of the summary")
    args = parser.parse_args(argv)

    main_path = args.root / MAIN_DOC
    appendix_path = args.root / APPENDIX_DOC
    pairing_path = args.root / PAIRING_DOC
    orchestration_path = args.root / ORCHESTRATION_DOC
    for p in (main_path, appendix_path, pairing_path, orchestration_path):
        if not p.is_file():
            print(f"ERROR: document not found: {p}", file=sys.stderr)
            return 2

    main_text = read_doc(main_path)
    appendix_text = read_doc(appendix_path)
    pairing_text = read_doc(pairing_path)
    orchestration_text = read_doc(orchestration_path)

    main_version, main_hdr_errors = extract_header_version("main", main_text)
    appendix_version, app_hdr_errors = extract_header_version("appendix", appendix_text)
    pairing_version, pair_hdr_errors = extract_header_version("pairing", pairing_text)
    orchestration_version, orch_hdr_errors = extract_header_version("orchestration", orchestration_text)

    results = [
        check_point1_numbering(main_text),
        check_point2_crossrefs("main", main_text),
        check_point2_crossrefs("appendix", appendix_text),
        check_point2_crossrefs("pairing", pairing_text),
        check_point2_crossrefs("orchestration", orchestration_text),
        check_point6_version_consistency(main_text, main_version),
        check_point8_version_sync(main_version, appendix_version),
        check_point8_version_sync(main_version, pairing_version,
                                  label="pairing appendix", suffix="_pairing"),
        check_point8_version_sync(main_version, orchestration_version,
                                  label="orchestration appendix", suffix="_orchestration"),
    ]
    if main_hdr_errors or app_hdr_errors or pair_hdr_errors or orch_hdr_errors:
        results.append({"check": "header_version_markings", "ok": False,
                        "errors": main_hdr_errors + app_hdr_errors + pair_hdr_errors + orch_hdr_errors})

    all_ok = all(r["ok"] for r in results)
    report = {"root": str(args.root), "main_version": main_version,
              "appendix_version": appendix_version,
              "pairing_version": pairing_version,
              "orchestration_version": orchestration_version,
              "all_ok": all_ok, "results": results}

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for r in results:
            status = "OK  " if r["ok"] else "FAIL"
            print(f"[{status}] {r['check']}")
            for e in r.get("errors", []):
                print(f"       - {e}")
        print(f"\nResult: {'ALL GREEN' if all_ok else 'FAILURES FOUND'} "
              f"(main v{main_version}, appendix v{appendix_version}, "
              f"pairing v{pairing_version}, orchestration v{orchestration_version})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
