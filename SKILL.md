---
name: bootstrap-repository-harness
description: Use ONLY when bootstrapping, migrating, or rebuilding a software repository's development-agent harness. Inspect the repository, obtain user decisions for module, state ownership, boundary, or contract design changes, then create or update tool-neutral AGENTS.md, authoritative docs, and justified repository skills with explicit invocation rules. Do not use for ordinary implementation, review, or exploration after the harness is current.
metadata:
  audience: software-engineering
  workflow: repository-bootstrap
---

# Repository harness bootstrap

Turn the repository into a durable, tool-neutral development contract: a concise root `AGENTS.md`, focused source-of-truth docs, and only the repository skills that serve a recurring workflow. Complete all approved edits in the same invocation. Do not stop at a generic audit or hand the user templates to copy.

After bootstrap succeeds, future development follows the repository's `AGENTS.md`, docs, and routed workflows rather than this global skill.

## Use when

- Bootstrapping or rebuilding a repository development harness.
- Creating, migrating, shortening, or reorganizing `AGENTS.md`.
- Extracting repository rules into authoritative docs or portable Agent Skills.
- Replacing tool-specific agent configs with a tool-neutral repository contract.
- Documenting modules, state ownership, boundaries, contracts, testing, or verification workflows as part of that setup.

## Do not use when

- Implementing features, fixing bugs, refactoring, reviewing code, or explaining a repo read-only.
- Making a small edit to one already scoped repository rule.
- Creating a vendor-specific agent config only.
- Reapplying generic boilerplate after the repository contract is already current.

## Required durable contract

Every successful bootstrap must materialize this exact `## Engineering Principles` section in the repository root `AGENTS.md`. Copy all nine bullets verbatim in this order. Do not summarize, paraphrase, reorder, omit, or replace the block with a link or a nested file. Surrounding repository rules may be stricter, but must not contradict or narrow these principles.

```markdown
## Engineering Principles

- Backward compatibility is not a default goal. Delete superseded code paths and
  contracts once removal is approved instead of keeping compatibility layers,
  fallbacks, or dual paths. Keep active documented contracts until an approved
  design change replaces them.
- Use the simplest implementation that satisfies current requirements. Do not
  add speculative abstractions, configuration, or indirection. Justify any complex
  mechanism with a concrete requirement, reproduced failure, or measured
  bottleneck, and explain why a simpler design fails. Optimize performance only
  with relevant measurements.
- Deliver the smallest end-to-end working version first, then layer capabilities
  onto stable behavior.
- Keep components modular with explicit responsibilities and separation of
  concerns. Preserve documented ownership and dependency rules.
- Before implementing new functionality or adding a dependency, check existing
  dependencies' documentation, APIs, and type definitions for the capability.
- Prefer a mature, maintained library when it lowers complexity or improves
  reliability. Do not reimplement common functionality without a concrete
  reason.
- Make architecture decisions for long-term evolution. Do not adopt a temporary
  design you already expect to replace.
- Before designing an unfamiliar solution, study how mature products, standards,
  or established implementations solve the problem. Prefer proven patterns and
  conventions.
- Before modifying, relaxing, bypassing, or replacing an existing mechanism,
  trace how it formed from git history, design docs, and tests to avoid
  A-to-B-to-A oscillation loops. Preserve or explicitly retire its historical
  invariants; if constraints conflict or the mechanism has already flipped
  repeatedly, stop and redesign from first principles instead of patching.
```

## Core rules

- Treat the repository as evidence. Never invent commands, modules, owners, contracts, supported environments, or future capabilities. Mark inferences as inferences.
- Keep `AGENTS.md` concise. Put detailed facts in focused docs and link to them. Never copy detailed facts into both `AGENTS.md` and a skill.
- Keep generated files tool-neutral by default. Do not create `.cursor/`, `.claude/`, `.opencode/`, or `.codex/` directories without explicit user approval.
- Docs record facts and approved design. Skills record conditional, multi-step workflows.
- Module decomposition, state ownership, architectural boundaries, and public or internal contracts are design decisions. Never change or invent them without an explicit user decision.
- Every important mutable state domain needs one authoritative runtime owner and one documented mutation path.
- Link prose rules to existing mechanical checks (tests, schemas, linters, CI, scripts). Do not add application code, dependencies, hosted CI, or target-mutating scripts unless approved.
- Preserve useful existing instructions and unrelated working-tree changes. Never discard conflicting or historical material silently.
- Never create persistent agent session ledgers such as `agents/PLAN.md`, `agents/TODO.md`, or `agents/LOG.md`.

## Document authority

Apply explicit user and runtime instructions first. Inside the repository, the closest scoped `AGENTS.md` applies to files being edited.

Classify repository documents with this precedence unless the repository declares another policy:

1. Scoped repository instructions (`AGENTS.md`).
2. Normative standards and accepted architecture decisions.
3. Current product, API, configuration, deployment, and operational contracts.
4. Current module summaries and ownership maps.
5. Plans, TODO lists, migration inventories, reports, and historical evidence.

Lower-authority material cannot override higher-authority material. When authoritative sources conflict on a design choice, stop at the design decision gate.

## Workflow

### 1. Inspect and profile the repository

Read representative implementation and tests, not only docs. Build an evidence-backed profile from:

- Root and nested `AGENTS.md`, `README`, and existing docs (architecture, standards, APIs, ops, tests, ADRs, plans).
- Source, test, script, package, deployment, and generated-code layouts.
- Manifests, lock files, lint/type/test/build configs, and CI definitions.
- Public APIs, internal interfaces, events, schemas, configs, persisted formats, CLIs, and lifecycle semantics.
- Stateful or side-effecting resources (databases, files, caches, queues, processes, devices, remote services).
- Existing repository skills, agent configs, and current `git status`.

Also interview the repository on runtime verification:

- **Target**: what a user or caller touches (web UI, CLI/TUI, service/API, desktop/mobile app, library).
- **Run**: how the project builds and starts locally, including ports, env vars, migrations, and seed data.
- **Drive**: existing test harnesses or programmatic entry points.
- **Observe**: what artifacts prove behavior (exit codes, logs, HTTP responses, DB state, screenshots).
- **Isolate**: whether multiple instances can run side by side without clobbering shared state.

Run safe, read-only default checks (such as unit tests, linters, typechecks, or `--help`) to confirm documented commands work. Never run destructive, privileged, credentialed, or remote commands without approval.

**Re-calibrating an existing harness:** When a root `AGENTS.md` already exists, run `python3 scripts/verify_harness.py --repo-root <repo-root>` upfront as a read-only baseline diagnostic (surfacing canonical-principle drift, broken links/paths, legacy `skills/` dirs, and unregistered skills), and diff documented modules/processes, public commands, verification gates, and workflows against live manifests and entrypoints. Preserve proven repository-specific invariants rather than flattening them back into generic boilerplate.

Before proposing any design change, check existing dependencies' docs and type definitions, and study how mature products or standards solve the problem. Retain those sources as decision evidence.

### 2. Classify material

Route every rule or fact to one destination:

| Material | Destination |
| --- | --- |
| Canonical engineering principles | Exact `## Engineering Principles` block in root `AGENTS.md` |
| Short rule needed on most tasks | Root or scoped `AGENTS.md` |
| Architecture, module, state, boundary, or contract fact | Focused authoritative doc |
| Conditional, repeatable, multi-step workflow | Portable repository `SKILL.md` |
| Mechanically checkable invariant | Existing test, schema, lint, CI, or script |
| Historical rationale | Decision record or historical doc |
| Temporary execution progress | Do not persist |

### 3. Apply the user design decision gate

Documenting established current behavior may proceed. Any material choice affecting **modules**, **state ownership**, **architectural boundaries**, or **public/internal contracts** requires an explicit user decision before encoding it in authoritative docs or code.

When a design decision is needed, read [references/design-decision-gate.md](references/design-decision-gate.md) for the exact change triggers and the consolidated 8-item decision packet format. If the user defers a decision, record it as `unresolved` with evidence and impact, and do not present the recommendation as settled architecture.

### 4. Materialize the approved files

Prefer existing directory structures and filenames. Do not create empty docs or a parallel hierarchy merely to mirror this skill.

#### Step 4a. Root `AGENTS.md` first

1. Resolve the repository root (version-control root when present, otherwise primary manifest root). If ambiguous, stop and ask.
2. Inspect the root `AGENTS.md` including uncommitted changes.
3. Create or update `## Engineering Principles` with the exact canonical block above. Preserve unrelated content. If an existing section cannot be safely delimited or conflicts structurally, stop and ask.
4. Fill in only the repository-supported sections of root `AGENTS.md`:
   - Scope and explicit non-goals.
   - Read-first paths and document authority.
   - Change scope and implementation workflow.
   - The design decision rule: changes to module decomposition, state ownership, architectural boundaries, or public/internal contracts require documenting current evidence, presenting options and a recommendation, obtaining a user decision, and recording it before implementation.
   - Key architecture and state ownership invariants needed on most tasks.
   - Safe default verification commands (verified to work), distinguishing fast focused inner-loop selectors from full-suite and explicit integration gates, plus the repository's test-layer placement rule when multi-layer suites exist.
   - Enforced rules table (`Rule | Enforced by | Failure mode prevented`) when the repository already has custom lints, structural invariants, or baseline ratchets—pointing to mechanical checks instead of duplicating enforceable rules as bare prose.
   - External side-effect and destructive-operation safeguards.
   - Documentation synchronization rules.
   - Repository workflow routing table (when repository skills exist).
   - Definition of done.
5. Add nested `AGENTS.md` files only where a real subproject has distinct commands or constraints. State that the closest file applies. Do not copy the root contract into every subdirectory.

#### Step 4b. Authoritative documentation

If focused docs are missing or disorganized, read [references/authoritative-docs.md](references/authoritative-docs.md) and create or update only the authorities justified by real repository content. Keep a documentation index that separates current sources of truth from plans and historical records.

#### Step 4c. Portable repository skills

Zero generated repository skills is valid. Only create a skill when a conditional, repeatable, multi-step workflow earns its place. Read [references/portable-skills.md](references/portable-skills.md) for qualification rules, tool-neutral placement, the routing table, skill skeleton, `design-change`, `mechanism-change`, and tool-neutral `verify-<app>` guidance.

### 5. Verify before reporting done

1. Run the mechanical validator from this skill's directory:

```bash
python3 scripts/verify_harness.py --repo-root <repo-root>
```

   Fix every `FAIL` before continuing. If the validator cannot run, report the blocker and do not claim bootstrap succeeded.
2. Check the non-mechanical items:
   - Every module, state ownership, boundary, and contract claim is backed by repository evidence or an approved decision.
   - Unresolved design or ownership questions are marked `unresolved`, not stated as settled facts.
   - Every documented default verification command was actually executed during inspection, or explicitly marked as unrun with the reason.
   - No unapproved application code, dependencies, CI changes, or target-mutating scripts were added.
   - Moved or retired docs leave no stale references across the repository.
   - `git diff` preserves all unrelated working-tree changes.
   - Any repository-provided doc or link checker was run; never imply that application tests validate docs alone.

## Stop and ask

Pause and batch related questions into one concise request (lead with one recommendation and concrete tradeoffs) when:

- The repository root or root `AGENTS.md` target is ambiguous, unwritable, or has an unsafe structural conflict.
- A module, state owner, boundary, or contract requires a design choice, or authoritative sources conflict.
- Multiple state writers exist with no established owner.
- Choosing a doc or skill path would collide with an application-owned directory.
- A vendor-specific agent directory is requested or appears necessary.
- Deleting or replacing material risks losing useful history.
- Verification requires credentials, real hardware, remote targets, root privileges, or destructive actions.
- Requested scope expands into application code, dependencies, CI, deployment, or new enforcement scripts.

## Completion report

Report concisely:

- Changed and preserved files, plus the resolved root `AGENTS.md` path.
- Result of `scripts/verify_harness.py` (including canonical block verification).
- Document authority and workflow routing summary.
- Approved design decisions and any `unresolved` ownership, boundary, or contract items.
- Generated skills with their positive and negative triggers (or why none were created).
- Verification commands run, commands omitted (with reasons), and residual risks.
