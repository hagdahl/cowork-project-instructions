# Cowork — Agent orchestration appendix (programmatic sub-agent workflows)

> Version 0.61
> Appendix to `cowork-project-instructions.md`. The version number follows the main document's number.

---

## What this appendix is

This appendix describes a vendor-neutral operating pattern for a **single participant** to accomplish **one bounded task** by decomposing it across many short-lived sub-agents and recombining their results — a *fan out → loop → verify → compose* orchestration — when the task's breadth, or the value of independent cross-checking, exceeds what one linear pass does well.

It is independent of:

* AI vendor, model or product;
* the specific orchestration facility (a sub-agent delegation primitive, a workflow runner, a script that spawns workers, or manual sequential passes);
* operating system and execution environment;
* whether the orchestrated units run concurrently or one at a time.

Like the implementation appendix and the agent pairing appendix, this appendix is **descriptive, not normative**. It grants no authority beyond the main standard; A1–A7 and the relevant PART B principles remain controlling. Where wording below reads as mandatory ("must", "never"), it restates a rule that already exists in the main standard — most often A1, A2 or A4 — and cites it; everything else is recommended practice a project may adapt with documented reasons (B4).

*Concretization of: A4, B4, B11, B12.*

## What this appendix is not

* Not a requirement to use sub-agents. Most tasks are a single linear pass; orchestration is chosen only when breadth or independent cross-checking justifies it (proportionate control, B12).
* Not a substitute for independent review by a *distinct* participant — that is the agent pairing appendix's subject. The Verify phase here is intra-task self-checking, not independent review.
* Not authority to merge, publish, deploy or incur cost because several sub-agents agreed. External effects remain human-gated (A1).
* Not a role model. Durable roles (Human Owner, Implementer, Reviewer) and their collaboration live in the agent pairing appendix; this appendix describes execution *within* a single role.
* Not a way to manufacture review independence by relabeling a sub-agent "verifier".

*Concretization of: A1, A4, A5, B12.*

## Relation to the agent pairing appendix

The two multi-agent appendices are complementary and non-overlapping; each owns a distinct layer, and this section is the seam between them.

The **agent pairing appendix** (`agent-pairing-appendix.md`) governs collaboration *between* durable, human-assigned roles across a repository — task contracts, Git-integration authority, review independence between distinct participants, workspace isolation and publication boundaries.

This **orchestration appendix** governs how *one* such role executes a single bounded task by directing ephemeral sub-agents. Orchestration operates **inside** a role, never above it. The boundaries:

* **The orchestrator is one participant** under the pairing model (typically an Implementer). Its sub-agents are *workers*, not role-holders: they hold no durable authority, own no workspace, and never integrate to Git on their own.
* **The Verify phase is not independent review.** It concretizes A4 (self-verification within the participant's own work); it does not create the independent review by a *distinct* participant that the pairing appendix requires. A sub-agent relabeled "verifier" inside the same orchestration is not an independent Reviewer — see the pairing appendix, *Role rotation and review independence*.
* **Parallel file mutation is the pairing appendix's territory.** When sub-agents write files concurrently, the pairing appendix's *Environment-neutral workspace model* applies in full (an isolated workspace or worktree per concurrent writer; never two writers on one working tree). This appendix does not restate it — it defers to it.
* **Data, publication and integration boundaries are unchanged.** A2 (personal data), the *Publication from a clean snapshot* rule and A1's human gate govern regardless of how many sub-agents produced the content — see the pairing appendix, *Public-repository boundary and safety gates*.

Reciprocally, the pairing appendix's *What this appendix is not* points here for a single role's internal sub-agent orchestration.

*Concretization of: A1, A2, A4, A7.*

## Core principle

**Decompose into independent bounded units; run each under a least-privilege brief; verify survivors adversarially; compose only what survives — and report what did not.**

The value of orchestration is breadth (covering more than one linear pass can) and independent cross-checking (catching what a single pass asserts confidently but wrongly). Both are lost if the units are not genuinely independent, if the checking only confirms, or if incomplete coverage is reported as complete. Throughout this appendix, *independent* describes units and checks that do not depend on one another; it is never the independent review by a distinct participant — that remains the pairing appendix's, and this pattern does not provide it.

*Concretization of: A4, A5, A7.*

## The pattern

Four phases. Not every task needs all four — scale to the task (B12). A small task may fan out and compose with no loop; a single-pass task needs none of this.

1. **Fan out** — split the task into independent units and run one sub-agent per unit.
2. **Loop** — repeat until a completion criterion is met (target reached, nothing new found, or budget spent).
3. **Verify** — adversarially cross-check each candidate result before it is admitted.
4. **Compose** — synthesize the verified survivors and state coverage honestly.

*Concretization of: A4, A5, B12.*

### Phase 1 — Fan out

Split the task into units that do not depend on one another and give each sub-agent one bounded unit. Each sub-agent works from a **least-privilege brief** that carries only the context and authority its unit needs — a broad, ambient brief is the orchestration form of over-privilege (A7).

Each sub-agent returns a **structured result** matching an agreed shape (a contract), not free prose the orchestrator must re-interpret — predictable interfaces make the results machine-comparable and reduce silent divergence (B8, A4).

Units must be genuinely independent. A unit that needs another unit's output is a *chain*, not a fan-out, and belongs in a per-unit pipeline (see *Operating principles*).

**Sub-agent data discipline (restates A1's sub-agent delegation discipline and A2).** The orchestrator does not inherit a sub-agent's data awareness, and vice versa. Brief each sub-agent explicitly on personal-data handling when its unit can touch such material, and review its output against the same A2 criteria as your own; aggregates across several sub-agents' outputs are extra sensitive. This is the same discipline the pairing appendix applies to specialist sub-agents (its *Collaboration modes*, specialist consultation).

*Concretization of: A7, A1, A2, A4, B8.*

### Phase 2 — Loop

Repeat collection until an explicit completion criterion is met. Choose one:

* **To a target** — continue until a required count of verified results exists.
* **To exhaustion** — continue until a small number of consecutive rounds add nothing new.
* **To a budget** — continue while a bounded compute or time budget remains (B11 — compute choice and data minimization).

Discipline for the loop:

* **Deduplicate new results against everything seen so far**, not only against what was accepted. Deduplicating against accepted results alone lets rejected items reappear every round, and the loop never converges.
* **Preserve partial progress each round.** Results accumulate incrementally so a later round's failure does not discard earlier rounds (A6 — interruption-safe, updated as work proceeds rather than only at the end).
* **Log progress per round** so the run is reconstructable after the fact (B8).
* **Respect the budget even when the criterion is unmet — and say so.** Stopping at a bound with the shortfall stated is honest; stopping silently is not (A4).

*Concretization of: A4, A5, A6, B8, B11.*

### Phase 3 — Verify

Before a candidate result is admitted to the output, cross-check it **adversarially**: the checker's brief is to *refute*, not to confirm, and to default to rejection under uncertainty. Where a result can fail in several distinct ways, distinct checkers with distinct lenses — correctness, data exposure, reproducibility — catch failure modes a single checker misses.

This concretizes A4: an AI-produced result is a proposal; a check is what turns it into a verdict, and an ambiguous outcome is marked for review rather than accepted. A material claim a checker cannot substantiate is **unverified, not established** — the honest outcomes are omission or an explicit pending marker, never silent admission.

The independence caveat is load-bearing: this is self-checking *within one participant*. It reduces confident-but-wrong results; it does **not** replace the independent review by a distinct participant that the pairing appendix defines, and it must not be reported as such.

*Concretization of: A4, A5.*

### Phase 4 — Compose

Synthesize only the verified survivors into the deliverable, and **state coverage honestly**: what was searched, what was admitted, what was rejected or left pending, which units failed or were skipped, and any bound that truncated the work (a top-N cap, a no-retry rule, sampling). A silent cap reads to the next reader as "everything was covered" when it was not; a completeness claim names the predicate it actually tested (A4).

A sub-agent response that reached a length or step limit is **incomplete until its stop condition is checked** — an unchecked truncated response gives false completeness (A4; the implementation appendix's silent-interruption discipline).

The composed result then re-enters the participant's normal path: its own self-verification (A4), the required independent review (the agent pairing appendix), and the human gate before any external effect (A1). Orchestration produces a *candidate result*, not an integrated one.

*Concretization of: A4, A5, A1.*

## Operating principles

These apply across all four phases.

* **Structured output is a contract.** Every sub-agent returns the agreed shape; the orchestrator validates against it rather than parsing free prose (B8, A4).
* **Parallel by default, chain when dependent.** Independent units run concurrently; a multi-step unit runs its own per-unit pipeline without a synchronizing barrier; wait for the whole set only when a step genuinely needs all prior results at once (for example, deduplication across the full result set). A barrier that is not needed wastes the faster units' time (B11 efficiency; A6).
* **Isolated failures do not halt the flow; unsafe failures do.** A sub-agent whose failure is isolated, classified and safe to skip is skipped and the remaining units proceed. A failure that raises a new A1-class condition (security, scope, personal data, production, cost or an irreversible effect), suspected data exposure or a data-integrity loss, corrupted or ambiguous shared state, or a systemic environment or contract failure that invalidates the remaining units, halts the flow and pauses or escalates instead (A1, A2). Every failed or skipped unit is named in the composed coverage statement, not only in a progress log — a skip that is logged but not disclosed is false coverage (A4, B8).
* **Proportionate scale.** The number of sub-agents and verify rounds scales to the task's breadth and risk — on the order of a handful for an ordinary task, more only when breadth justifies it, and none for a task a single pass handles (B12). Concurrency is itself bounded by the environment (typically on the order of a few to a few tens of concurrent sub-agents); orchestrate for correctness first, throughput second.
* **Least-privilege briefs.** Each sub-brief carries only the context and authority its unit needs (A7).
* **Sub-agent data discipline.** Brief on personal data, review output, treat aggregates as extra sensitive (A1, A2).
* **Honest completion.** No silent truncation: coverage and any bound that limited it are reported (A4, A5).

*Concretization of: A1, A2, A4, A5, A6, A7, B8, B11, B12.*

## Human gate and integration

Launching an orchestration that has cost, external effects, or that touches a production, security or personal-data surface is an A1 decision like any other. A recorded, bounded standing authorization can pre-authorize a recurring class of such runs (see the pairing appendix, *Standing authorization for recurring and asynchronous role work*), but a genuinely new A1-class effect that arises inside a run still pauses for approval.

The composed result carries no more authority than the participant that produced it. Merge, publication and deployment remain separate, human-gated actions (A1) — several sub-agents agreeing is not an approval.

*Concretization of: A1.*

## Degraded modes

* **No parallel orchestration facility.** Run the units sequentially in one context. The pattern's disciplines — bounded briefs, adversarial verification, honest coverage — still apply; record that concurrency was unavailable.
* **Verification cannot be independent within the run.** Treat the composed output as unreviewed and route it to the pairing appendix's review path before integration; do not report intra-task verification as independent review.
* **Budget too small for the criterion.** Return partial results with an explicit shortfall statement (A4), not a silent subset presented as the whole.
* **A unit turns out to depend on another.** It was mis-classified as independent; move it into a per-unit pipeline (chain), or sequence the two units, rather than letting two sub-agents race on shared state.

*Concretization of: A4, A5, B6, B14.*

## Anti-patterns

* Fanning out units that are not independent, so their results overwrite each other or depend on undelivered outputs.
* Two sub-agents writing the same working tree concurrently (the pairing appendix's core failure class).
* Relabeling a sub-agent "verifier" and reporting its pass as independent review.
* Admitting a result that no checker could substantiate.
* A silent cap (top-N, no-retry, sampling) reported as full coverage.
* Skipping a failed sub-agent whose failure raises an A1-class, data-exposure or data-integrity, shared-state or systemic condition, instead of halting or escalating.
* Reporting coverage that omits the units that failed or were skipped.
* Deduplicating only against accepted results, so rejected items cycle round after round and the loop never converges.
* Ambient, over-broad sub-briefs where a least-privilege brief would do (A7).
* Treating a length-limited sub-agent response as complete without checking its stop condition (A4).
* Launching a costly or externally-effecting orchestration without the A1 human gate.
* Presenting an orchestrated candidate as done before its own self-verification, the required independent review and the human gate.

*Concretization of: A1, A4, A5, A6, A7, B8.*

---

# Change log for this appendix

**v0.61** — Appendix introduced as the standard's third descriptive appendix (ADR-019), from a maintainer request to codify a model-agnostic *fan out → loop → verify → compose* orchestration pattern for a single participant directing ephemeral sub-agents within one bounded task. Classification per Quality control point 9: interpretability-gap treatment — the appendix concretizes existing principles (A1, A2, A4, A5, A6, A7, B8, B11, B12, B14) rather than proposing a new normative rule; A1–A7 and B1–B14 unchanged in count. Overlap with the agent pairing appendix reduced to cross-references (the *Relation to the agent pairing appendix* section): the pairing appendix owns durable roles, independent review and workspace isolation; this appendix owns intra-task orchestration. The version marking follows the main document's minor (ADR-005/017).
