# Cowork — Agent pairing appendix (role-based multi-agent collaboration)

> Version 0.61
> Appendix to `cowork-project-instructions.md`. The version number follows the main document's number.

---

## What this appendix is

This appendix describes a vendor-neutral operating pattern for technical collaboration between two or more AI agents and humans in one Git repository.

It is independent of:

* AI vendor, model or product;
* operating system;
* IDE or absence of an IDE;
* local, remote, containerized or sandboxed execution;
* whether a role is filled by an AI agent or a human.

The repository structure names **roles and tasks**, never products or individual participants. The Human Owner assigns available participants to roles for each task.

Like the implementation appendix, this appendix is **descriptive, not normative**. It grants no authority beyond the main standard; A1–A7 and the relevant PART B principles remain controlling. Where wording below reads as mandatory ("must", "never"), it restates a rule that already exists in the main standard — most often A1 or A2 — and cites it; everything else is recommended practice that a project may adapt with documented reasons (B4).

*Concretization of: A1, A3, A7, B9, B14.*

## What this appendix is not

* Not a requirement to use more than one agent.
* Not permission for agents to merge, publish, deploy or change production.
* Not a replacement for the project's task, handover, decision and changelog records.
* Not a product-specific configuration guide.
* Not a guarantee of independent review merely because two product names appear in a workflow.
* Not a description of how a single role internally orchestrates ephemeral sub-agents to execute one bounded task — that is the agent orchestration appendix (`agent-orchestration-appendix.md`). This appendix governs collaboration *between* durable roles; that one governs programmatic execution *within* a role.

*Concretization of: A1, A4, A5, B3.*

## Core principle

**Share history and task contracts; isolate mutable work; integrate only through reviewed Git changes.**

Participants may share the same repository history, task contract and evidence. Participants that write files should use isolated mutable workspaces. Integration should occur only after the required review, validation and human approvals.

Two independent writers should not modify the same working tree concurrently. This avoids overwritten changes, ambiguous attribution, invalid test states and accidental reintroduction of sensitive data. The implementation appendix's entries on *parallel agent sessions against the same Git repo* and on *a concurrent human user editing shared state* describe the observed failure class this principle prevents; this appendix describes the operating pattern that avoids it by construction.

*Concretization of: A2, A3, A4, B14.*

## Minimal role model

The minimum useful model contains three responsibilities. Additional roles are optional.

### Human Owner

The Human Owner:

* approves scope and material acceptance criteria;
* assigns participants to roles;
* decides matters covered by A1;
* resolves material disagreements and residual-risk decisions;
* controls merge, release and public publication unless explicitly delegated within the standard.

The Human Owner cannot be replaced by role reassignment between agents (this restates A1).

### Implementer

The Implementer owns the implementation workspace for the active task and:

* works within the approved task contract;
* makes attributable changes in logical groups;
* records decisions and assumptions;
* updates tests, documentation and CHANGELOG as required;
* performs self-verification;
* produces a durable handover with evidence.

Only one active participant should write to a given implementation workspace at a time.

### Reviewer

The Reviewer independently examines:

* the task contract;
* the actual diff rather than only the Implementer's summary;
* tests and validation evidence;
* privacy, secrets and environment-specific information;
* scope, rollback and documentation consistency.

The Reviewer classifies findings as blocking, advisory or accepted. Review independence depends on separate evidence examination, not on product identity.

### Optional roles

Projects may add roles when proportionate:

* **Coordinator** — frames and sequences tasks;
* **Specialist** — provides security, privacy, legal, accessibility, database or deployment expertise;
* **Integrator** — verifies that required approvals and checks exist before integration.

One participant may hold several compatible roles. For higher-risk work, implementation and final review should remain separated.

*Concretization of: A1, A4, A5, A7, B3, B4.*

## Role assignment

Roles are assigned at runtime rather than encoded permanently in repository paths.

A local role-assignment file may be used:

```yaml
# .local/role-assignment.yaml — not version-controlled
schema_version: 1
task_id: TASK-014
assignments:
  implementer: <runtime participant>
  reviewer: <runtime participant>
  specialist: null
  integrator: human-owner
```

Product names, account names and runtime identifiers may be environment-specific and should remain local. Understanding the repository history should never require them.

Committed records use role names and non-identifying task identifiers:

```yaml
implementer_role: implementer
reviewer_role: reviewer
integration_authority: human-owner
```

Git authorship may provide technical attribution where suitable, but public project records should not add personal names, account identifiers, workstation names or private service details merely to describe agent allocation (A2 — indirect identifiers count as personal data).

*Concretization of: A2, A3, B3, B9.*

## Collaboration modes

Pairing is broader than a single workflow. The task contract should state which mode is used.

### Mode 1 — Interactive pairing

The Implementer makes one bounded change while the Reviewer examines the plan, diff or test result before the next change. Only the Implementer writes to the implementation workspace.

Suitable for: complex logic; unfamiliar code; security-sensitive design; situations where rapid challenge is valuable.

### Mode 2 — Asynchronous implementation and review

The Implementer completes a logical change and handover. The Reviewer then examines the committed diff in a separate workspace and returns findings.

Suitable for: most normal-risk repository work; agents that cannot share an interactive session; work performed at different times.

### Mode 3 — Parallel bounded work

Several Implementers work on explicitly non-overlapping scopes in separate branches or worktrees. A Reviewer or Integrator checks the combined result after each contribution has been reviewed independently.

Parallel work should have:

* explicit file or module ownership;
* identified integration points;
* no shared uncommitted workspace;
* an integration order;
* combined validation after merge or rebase.

### Mode 4 — Specialist consultation

A Specialist analyzes a bounded question and returns advice or review evidence without becoming the Implementer. The primary role remains responsible for applying and validating the result. When the Specialist is a sub-agent with read access to material that may contain personal data, A1's sub-agent delegation discipline applies in full (explicit personal-data brief, output review, aggregate caution).

*Concretization of: A1, A3, A4, A7, B3, B14.*

## Environment-neutral workspace model

Each active writing responsibility should have an isolated mutable workspace.

Acceptable mechanisms, in typical order of preference:

1. Git worktree per active implementation branch;
2. separate clone per writing role;
3. ephemeral container or sandbox per writing role;
4. serialized access to one working tree with an explicit handover and no concurrent writers.

Conceptual layout:

```text
<workspace-root>/
├── integration/               # clean default-branch workspace
├── workspaces/
│   ├── task-014-implementation/
│   ├── task-014-review/
│   └── task-014-specialist/
└── private-data/              # outside every repository worktree
```

Names identify the task or responsibility, not the product filling it.

Git worktrees are often efficient because they share object storage while keeping checked-out files and indexes separate. Separate clones or isolated environments remain valid where worktrees are unavailable. Note the main standard's A3 guidance for synced storage: on a cloud-synced surface, worktree and git-dir placement follow the separate-git-dir pattern, and a synchronized folder is not a substitute for Git rollback or workspace isolation.

*Concretization of: A2, A3, B9, B14.*

## Branch convention

Branches should identify task and responsibility rather than vendor:

```text
work/<task-id>-<short-description>
review/<task-id>-<short-description>
specialist/<task-id>-<short-description>
```

Examples:

```text
work/TASK-014-add-export
review/TASK-014-security-review
```

A project may choose another documented convention. Permanent branches named after AI products or models reduce portability and should be avoided.

Task branches should be short-lived and start from an updated protected default branch. Branch creation remains subject to the main standard's human-in-the-loop boundaries for Git operations (A1).

*Concretization of: A3, B9.*

## Repository structure

The baseline is B9's standard project structure; collaboration adds durable records for tasks, handovers and reviews. One possible layout:

```text
00_admin/
├── TASKS/
├── HANDOVERS/
├── REVIEWS/
├── DECISIONS/
└── TEMPLATES/
```

All names above are examples — equivalent names are acceptable, and B9 permits documented project-specific adaptations. Hosting-service-specific directories (such as a `.github/` directory with pull-request templates and workflow definitions) and ecosystem conventions (such as a top-level agent-instructions file) are examples of what a project *may* add for its chosen platform, not part of the pattern; the pattern itself is platform-independent (this follows the main standard's principle-first, example-after discipline).

The important properties are:

* one authoritative task contract;
* durable handover and decision records;
* attributable implementation;
* review evidence proportionate to risk;
* no runtime identity mapping or private data in the public repository.

*Concretization of: A2, A3, B2, B3, B4, B9.*

## Task contract

Before implementation, create or approve a task contract such as:

```markdown
---
task_id: TASK-014
status: approved-for-work
collaboration_mode: asynchronous-review
risk_level: normal
implementation_role: implementer
review_role: reviewer
integration_authority: human-owner
---

# Outcome

Describe the observable result.

# In scope

- Explicit files, modules or behaviors.

# Out of scope

- Explicit exclusions.

# Acceptance criteria

- [ ] Criterion one
- [ ] Criterion two

# Data and security constraints

- No personal data in repository content, fixtures, logs or examples (A2).
- No secrets or environment-specific identifiers (A2).
- External effects require the controls in A1.

# Required validation

- Test command or method
- Static checks
- Privacy and secret review
- Documentation/diff consistency review
```

The task contract is the durable source of truth. Chat transcripts may provide context but should not be the only statement of scope or acceptance (B3 — chat history is not a handover mechanism).

**Deliverable-facing identification is a domain and contract property.** Some deliverable classes are designed to identify parties — reference lists, tender responses, application documents. Whether identifying information belongs *inside* such a deliverable is decided by the deliverable's domain convention and the task contract, so contracts for such deliverables state the identification expectation explicitly (and, conversely, a task that requires anonymised deliverables says so explicitly). See *Public-repository boundary and safety gates* for the boundary against A2.

*Concretization of: A1, A2, A4, A5, B3, B4.*

## Standing authorization for recurring and asynchronous role work

A Human Owner may give a bounded role a standing mandate to act on recurring triggers — scheduled monitoring, asynchronous review rounds, agreed follow-up actions — without requesting confirmation before every execution. The main standard's A1 recognizes such a recorded, bounded standing authorization as a form of explicit approval for the enumerated action class; this section describes what the durable record contains so that the envelope is auditable.

The durable task contract states:

* the trigger or cadence and the observation window;
* the sources the role may read;
* the external writes that are authorized (for example issue comments);
* decisions delegated to the role;
* actions reserved for the Human Owner;
* escalation predicates;
* reporting destinations; and
* expiry or revocation conditions.

Within that recorded authorization envelope, the participant acts when triggered and reports afterwards. The standing mandate should not be converted into a recurring confirmation prompt — over-asking defeats the purpose of monitoring and delays the correction loop. New questions concerning security, scope, personal data, production, cost or irreversible effects that fall outside the envelope are escalated to the Human Owner. Review authority does not imply authority to merge, publish, deploy, close another participant's issue or accept residual risk. Human Owner decisions recorded in the durable issue or task history remain applicable in later runs until superseded.

*Concretization of: A1, A4, A7, B3, B4, B14.*

## Standard work cycle

### 1. Frame

1. Draft the task contract.
2. Review ambiguity, testability, data exposure, external effects and rollback.
3. Obtain Human Owner approval for material scope and all A1 decisions.

### 2. Implement

1. Create an isolated task branch and workspace.
2. Confirm a restorable baseline.
3. Implement in logical groups.
4. Update tests, documentation, decision records and CHANGELOG as applicable.
5. Run required self-verification.

### 3. Handover

The Implementer records: task and branch/commit reference; files changed; decisions and assumptions; commands or methods used for validation; privacy and security assessment; known limitations; requested review focus.

### 4. Review

The Reviewer:

1. reads the task contract;
2. examines the actual diff;
3. reproduces proportionate tests where access permits;
4. checks acceptance criteria, rollback, data exposure and documentation consistency;
5. records findings and residual risk.

**Material unverified claims follow the task contract's evidence path before deletion.** A claim the Reviewer cannot trace to the task's designated sources is *unverified*, not established as false — a designated single source of truth is rarely a complete record. For a material claim, where the task contract permits and the owner or source-holding participant is reachable, the finding routes to them for confirmation; a documented confirmation from a participant competent and authorized for that fact becomes part of the evidence base, while technical, legal or safety claims still need primary or corroborating support. Where the holder is unavailable or the contract restricts the evidence path, the honest outcomes are omission or an explicit pending marker — not silent deletion, and not unconditional escalation of immaterial points. Deletion after the contract's evidence path is exhausted can be the correct outcome; deletion *instead of* the evidence path is itself a correctness risk. Facts confirmed this way should flow back into the source document so the source improves over time. (This applies the main standard's uncertainty rule to the review step.)

### 5. Correct

Blocking findings return to the Implementer. Changed areas are revalidated and re-reviewed. The loop ends when findings are resolved or validly escalated.

### 6. Integrate

The authorized Integrator confirms that required evidence and approvals exist. Merge, publication and deployment remain separate controlled actions (A1).

*Concretization of: A1, A3, A4, A5, B2, B3, B4.*

## Handover template

```markdown
---
schema_version: 1
task_id: TASK-014
from_role: implementer
to_role: reviewer
status: ready-for-review
branch: work/TASK-014-add-export
commit: <commit-id>
---

# Result

## Changed

- `path/to/file`

## Decisions and assumptions

- Decision reference or cautious assumption.

## Validation evidence

| Check | Command or method | Result |
|---|---|---|
| Tests | `<command>` | pass/fail/not-run |
| Static checks | `<command>` | pass/fail/not-run |
| Secret scan | `<command or method>` | pass/fail/not-run |
| Personal-data review | `<method>` | pass/fail/not-run |

## Rollback

Describe the commit, revert or restore procedure.

## Known limitations

- Limitation or `None known`.

## Requested review focus

- Specific files, risks or design questions.
```

A handover communicates evidence. It does not make unexecuted checks pass and does not transfer responsibility for unsupported claims (A4 — `not-run` is a valid and honest validation state; claiming an unexecuted check passed is not).

*Concretization of: A3, A4, B2, B3.*

## Review template

```markdown
---
schema_version: 1
task_id: TASK-014
reviewer_role: reviewer
reviewed_commit: <commit-id>
verdict: changes-requested
---

# Review

## Blocking findings

1. Finding, evidence and required outcome.

## Advisory findings

1. Improvement that does not block acceptance.

## Validation reproduced

| Check | Result | Evidence |
|---|---|---|
| Acceptance criteria | pass/fail | reference |
| Tests | pass/fail/not-run | command or limitation |
| Privacy/security | pass/fail | method |
| Documentation consistency | pass/fail | files checked |

## Residual risk

Describe remaining risk and who is authorized to accept it.
```

Findings carry a lifecycle that outlives the single verdict. When work continues across related issues, commits or release loops, a re-review handover includes a **findings register** that marks each earlier finding — including advisories from related reviews — as open, resolved, accepted, deferred or superseded. *Accepted* means the authorized Human Owner has accepted the residual risk, recorded with a reference to that decision — an Implementer's acknowledgment does not close a finding. This prevents a successful blocking-finding correction from being read as closure of every known observation; advisories are the findings most easily lost between loops. Finding references use an unambiguous namespace, prefixed per review round where several reviews coexist (e.g. `I5-BF-2` for issue 5's blocking finding 2), so they collide neither with the main standard's principle identifiers nor with each other across rounds.

*Concretization of: A1, A4, A5, B3, B4.*

## Split-surface review reporting (public verdict, private evidence)

A review may be reported across more than one surface — a public collaboration surface (issues, pull requests) and a private, access-limited record — when the verdict can be published but the supporting evidence cannot safely be. This separates the *publication class of the verdict* from the *publication class of its evidence*, without letting either weaken the review. It applies after A1 has authorized the review action itself.

Where the surfaces differ, the **task contract** classifies the review destinations and the disclosure constraints: which surface carries the verdict, which carries the evidence, and what must not become public. On the public surface, publish only what is safe — the verdict, public evidence, the finding identifiers and lifecycle states, and the next required action. Restricted evidence and full finding detail are retained in an **approved private review record** tied to the task contract's destination, audience and disclosure constraints.

Discipline:

* The **same finding lifecycle** (open / resolved / accepted / deferred / superseded) is preserved across both surfaces, using the same finding namespace as the *Review template*.
* Sanitization for the public surface must not change the verdict, erase that activity occurred, or overstate verification — a public "no findings" or "no activity" result that hides real findings is a misrepresentation (A4).
* A private or local record is not an A2 exemption: it remains subject to A2 in full (secret non-reproduction, data minimization, access limitation), and a public link or reference must not reveal the existence or location of a private record when that fact is itself sensitive.
* Public finding identifiers and lifecycle states are required only where their disclosure is safe. When a finding — or even its category or existence — cannot safely be public, preserve its lifecycle in the approved private record and route the matter to the Human Owner; never manufacture a misleading public verdict or a false "no activity" result to fill the gap.

*Concretization of: A1, A2, A4, A7, B3, B4, B14.*

## Public-repository boundary and safety gates

Multi-agent collaboration does not reduce A2's requirements — every participant assesses content before it enters version control, and the main standard's rules own this area in full: A2 (secrets and personal data, indirect identifiers, staging discipline — named files or patch mode, never blanket staging where personal-data risk exists) and *Publication from a clean snapshot* under Mandatory project artifacts (a clean current tree does not prove a clean history; public artifacts are built from a fresh snapshot).

What collaboration adds on top of those rules:

* **Role records are the only collaboration metadata that goes public.** Committed and published records use role names and non-identifying task identifiers. Runtime identity mappings (which product or account filled which role), private paths and service details stay in local, non-version-controlled files; pseudonym-to-identity mappings stay outside every repository worktree. `.gitignore` is defense in depth, not permission to store private data inside the project root (this restates A2).
* **Per-handover gates.** Before handover or review: inspect the complete staged diff; run the task contract's required tests and checks; review generated and intermediate output directories; scan proportionately for secrets, personal data and environment-specific content; update CHANGELOG and rollback instructions where required.
* **Pre-publication gates are unchanged** — the main standard's clean-snapshot rule and history inspection apply regardless of how many participants produced the content, with the review and Human Owner approval defined by the task's risk level (A1).
* **Deliverable-facing identification is not an A2 exemption — and A2 is not a deliverable-content rule.** When a deliverable's domain convention requires identifying parties (see *Task contract*), a reviewer raises a finding when the task contract's data constraints are violated, not when the deliverable identifies parties it is designed to identify. Four questions stay separate: what the deliverable itself identifies (the domain and the task contract decide), what may enter version control or publication (A2 and the clean-snapshot rule decide), how content is stored, retained and transmitted (A2's discipline applies in full), and which recipients and identifiers are necessary (A2's minimization applies in full). A domain convention justifies named parties inside a private deliverable but waives nothing in A2 and authorizes no external send.

*Concretization of: A1, A2, A3, A4, A5, A7, B14.*

## Conflict and disagreement protocol

A material disagreement should not be resolved by silently changing scope or weakening a control.

Recommended sequence:

1. record the disputed point and evidence;
2. distinguish factual, design, risk-acceptance and preference disagreements;
3. test factual claims where possible — a claim that cannot be traced to the task's designated sources follows the review step's evidence path (unverified is not the same as false);
4. escalate unresolved security, scope, production, cost, personal-data or irreversible-action questions to the Human Owner (this restates the main standard's uncertainty rule and A1);
5. record the resulting decision (B4).

Integration should not proceed while a blocking finding remains unresolved unless the Human Owner validly accepts the residual risk and the main standard permits that acceptance.

*Concretization of: A1, A4, B4.*

## Role rotation and review independence

Roles are task-specific, not permanent identities.

The Human Owner may assign participants according to capability, tool availability, context limits and risk. A participant may implement one task and review another.

Changing a role label inside the same uninterrupted context does not by itself create independent review. Stronger independence comes from one or more of:

* a separate participant;
* a fresh context without hidden implementation reasoning;
* an isolated workspace;
* direct examination of the diff and evidence;
* human review.

For normal-risk work, one participant may coordinate and implement. For higher-risk work, implementation and final review should remain separated where feasible.

*Concretization of: A4, A5, A7, B14.*

## Degraded modes

**Only one AI agent is available.** Use the agent as Implementer, then perform a separate review pass in a fresh context where possible. Require human review before integration when risk or A1 requires it. Record that independent multi-agent review was unavailable.

**No worktree support.** Use separate clones or serialize access to one working tree with explicit handovers; concurrent writers remain the failure mode to avoid.

**No local execution capability.** Prepare patches and test instructions, but report validation as `not-run`. A participant with target-environment access performs the checks before integration (B14 — a participant without target-environment access cannot claim target verification).

**Unequal tool access.** Assign roles according to actual reach. A read-only participant can review. A participant without target-environment access cannot claim target verification.

**One participant must make a review fix.** The fix should remain attributable. Either return it to the Implementer or make it in a separate commit/branch that is reviewed by another participant or the Human Owner.

*Concretization of: A1, A3, A4, A7, B3, B14.*

## Minimum definition of done for paired work

Paired work can be reported complete when:

* the task contract and acceptance criteria are satisfied;
* implementation is attributable;
* the actual diff has received the required review;
* tests and checks have evidence or are explicitly marked not run;
* personal-data, secret and environment-specific-content controls pass;
* documentation and CHANGELOG agree with the implementation;
* rollback is documented where required;
* blocking findings are resolved or validly escalated;
* the authorized Integrator has approved integration.

*Concretization of: A2, A3, A4, A5, B2, B3.*

## Anti-patterns

* Directories or permanent branches named after AI vendors, products or models.
* Two independent writers modifying the same working tree concurrently.
* Treating chat history as the only task contract or handover.
* Letting the Implementer approve its own work merely by changing its role label.
* Allowing a Reviewer to silently rewrite the implementation without attributable review.
* Claiming tests passed when they were not run in an environment capable of running them.
* Storing role assignment, private paths or product account identifiers in public project files.
* Assuming a clean current tree means the Git history is safe to publish.
* Automatically merging or deploying because two agents agreed.
* Dividing parallel work without explicit boundaries or combined integration testing.

*Concretization of: A1, A2, A3, A4, A5, B3, B9, B14.*

---

# Change log for this appendix

**v0.61** — Two changes. **(1)** New section **Split-surface review reporting (public verdict, private evidence)** (issue #9): it separates the publication class of the verdict from that of its evidence — the task contract classifies destinations and disclosure constraints; the public surface carries only the safe verdict, public evidence, finding identifiers/lifecycle and next action; restricted evidence stays in an approved private record tied to the contract; the same finding lifecycle is preserved across surfaces; sanitization cannot change the verdict, erase activity or overstate verification; a private record is not an A2 exemption; and public identifiers are conditional on safe disclosure, with Human Owner escalation when a finding's existence is itself sensitive (reviewer I9-ADV-1). Concretizes A1, A2, A4, A7, B3, B4, B14. **(2)** A reciprocal cross-reference in *What this appendix is not* pointing to the new third descriptive appendix `agent-orchestration-appendix.md` (which points back here) — the two multi-agent appendices are complementary and non-overlapping (this appendix owns collaboration between durable roles; the orchestration appendix owns a single role's intra-task sub-agent execution). Version sync per ADR-005/017; per ADR-019 and issue #9. No other text changed.

**v0.60** — Three additions from the public repo's issues #6–#8, all interpretability-gap concretizations confirmed at intake. (1) New section *Standing authorization for recurring and asynchronous role work* (from issue #6, the first Reviewer-authored proposal): the durable contract contents of a recorded authorization envelope — trigger/cadence, readable sources, authorized external writes, delegated decisions, reserved actions, escalation predicates, reporting destinations, expiry/revocation — concretizing the main document's simultaneous A1 clarification (a recorded, bounded standing authorization is a form of explicit approval; recorded per the Human Owner's contract addendum on the issue). (2) *Task contract* and *Public-repository boundary and safety gates* gain the deliverable-identification boundary (from issue #7): what a deliverable identifies is a domain/contract property, distinct from version-control/publication admission, storage/retention/transmission and recipient minimization — A2 is narrowed in none of the four (the intake screening's advisory condition). (3) The *Review* step and the conflict protocol gain the evidence-path discipline for unverified claims (from issue #8): unverified ≠ false, material claims route to the competent source-holder before deletion, with the screening advisory's materiality, competence and contract conditions and the honest fallback outcomes (omission or pending marker). Sources are fully de-identified field reports; version sync per ADR-005/017.

**v0.59** — First content change since the appendix's introduction: the *Review template* section gains the findings-register discipline — re-review handovers carry a register marking each earlier finding (including advisories from related reviews) as open/resolved/accepted/deferred/superseded — *accepted* is an owner decision with a recorded reference — with an unambiguous, round-prefixed finding namespace (`I5-BF-2`) that collides neither with the main standard's principle identifiers nor across rounds (round-2 clarifications per I5-ADV-2). From the v0.58 review loop's recorded lessons (both roles); published for review as issue #5 before implementation.

**v0.58** — Content unchanged. Version marking bumped to v0.58 per ADR-005/017 in connection with the main document's v0.58 (two A4 concretizations; fourteen new implementation-appendix entries). The implementation appendix's extended *Parallel agent sessions* entry now cross-references this appendix's attribution discipline; no text here changed.

**v0.57** — The appendix introduced as a separate file, as the standard's second descriptive appendix (decision ADR-017 in the maintenance project's decision log). Origin: a proposal submitted via the public repo's issue channel per the External publication routine, pre-screened, de-identification-reviewed and classified at intake as an interpretability-gap treatment (no explicit pre-classification accompanied the submission; the maintainer classified it, since the appendix concretizes existing principles rather than proposing a new normative rule). Content edited from the submitted draft: overlap with A2, the clean-snapshot rule and the implementation appendix's parallel-session entries reduced to cross-references; hosting-service-specific structure items reframed as examples per the principle-first discipline; normative verbs reviewed so that mandatory wording only restates existing main-standard rules. The version number follows the main document's minor per the same synchronization model as the implementation appendix (ADR-005 extended by ADR-017).
