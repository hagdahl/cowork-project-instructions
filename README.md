# Cowork project instructions

A standard for how AI agents (Claude Cowork and similar) shall work in technical projects: version control, personal-data discipline, self-verification, idempotency, handover — as **PART A (non-negotiable)** and **PART B (should be followed)** principles.

> Current version: see the `> Version 0.NN` marking at the top of each document.

## Use it in five minutes

1. Open [`cowork-project-instructions.md`](cowork-project-instructions.md).
2. Paste its content as the **project instruction** of your new Cowork/agent project (or link the raw file).
3. That is it. The agent reads PART A/PART B, the start sequence and the work cycle, and applies them.

The companion [`cowork-implementation-appendix.md`](cowork-implementation-appendix.md) is descriptive: observed behaviors in common environment combinations (cloud-sync + Git friction, stdio service startup windows, encoding traps). Agents fetch it when an entry's area is touched — it is not pasted into project instructions.

The companion [`agent-collaboration-appendix.md`](agent-collaboration-appendix.md) describes agent-neutral multi-agent collaboration in three parts: **role-based pairing** (isolated workspaces, durable handovers, independent review and human-controlled integration between durable roles), **sub-agent orchestration** (one role running a single bounded task across many ephemeral sub-agents — fan out → loop → verify → compose), and **shared-workspace coordination** (asynchronous peer agents sharing an append-only artifact space across hosts — producer identity, a single-writer consensus index, an authorization envelope). Read it when two or more agents or humans collaborate in one repository, when orchestrating sub-agents within one role, or when peer agents coordinate asynchronously across hosts. Like the implementation appendix, it is descriptive and fetched when relevant.

The former filenames [`agent-pairing-appendix.md`](agent-pairing-appendix.md) and [`agent-orchestration-appendix.md`](agent-orchestration-appendix.md) remain as anchor-compatible shims that redirect to the corresponding part of the collaboration appendix, so existing deep links keep working (ADR-020).

## What is in the standard

PART A: human in the loop, secrets and personal data, Git and rollback, validation and self-verification, definition of done, idempotency, least privilege. PART B: architecture analysis, changelog, handover, decision log, user guide, environment pinning, data quality/schema, error handling, structure and naming, glossary, compute choice, proportionate control, centralized configuration, execution vs target environment. Plus a start sequence for new projects, an agent bootstrap and instruction-files contract, an ongoing work cycle, conflict resolution and a reporting format.

## Verify the documents

`tools/qa_static_checks.py` (Python 3, standard library only) checks numbering integrity, cross-reference validity and version-marking consistency of the three canonical documents, plus anchor-compatible shim checks for the two former appendix filenames:

```
python tools/qa_static_checks.py
```

Expected result on a released version: `ALL GREEN`. (v0.55 shipped with three stale internal references in the appendix, flagged by the script and fixed in v0.56.)

`tools/check_reference_integrity.py` is the maintenance repo's file-reference checker; it expects the full maintenance tree and will not run against this repo's layout. It is included for transparency about how the standard is maintained.

## Contribute lessons

Experiences from applying the standard are welcome — they are the standard's main improvement engine. Open an issue using the **Lessons-learned submission** template. Please pre-classify per the standard's quality-control point 9 (rule gap vs interpretability gap) and pre-screen against existing issues and the change log. Submissions are append-only: issues are never deleted; processed entries are marked "processed in v0.NN".

**Never include personal data, organization names, project names, file paths or secrets in an issue.** Generalize first — the same de-identification discipline the standard applies to itself.

Typos and broken references: use the **Error report** template.

## Maintenance model

This public repo is a **publication artifact** built from a clean snapshot of a private maintenance repo. It is updated at every version bump and never edited in isolation — content pull requests cannot be accepted as a change path around the maintenance routine; use issues instead. The documents' own change logs describe each version's changes.

## License

Everything in this repository — documents and scripts — is licensed **MIT**. See `LICENSE`.
