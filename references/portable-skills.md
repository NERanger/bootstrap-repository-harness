# Portable repository skills guide

Zero generated repository skills is valid. Prefer a small set of high-value workflows over overlapping skill catalogs.

## Qualification criteria

Generate a repository skill only when all six conditions hold:

1. The workflow is conditional, not needed on every task.
2. It is repeatable with multiple ordered steps or decisions.
3. It has stable inputs, prerequisites, validation, and completion evidence.
4. It has a clear activation trigger and negative boundary.
5. Putting the full workflow in `AGENTS.md` would bloat routine context.
6. The repository already contains enough real behavior to ground every step without invention.

Do not generate a skill for a few commands, static architecture facts, routine coding discipline, speculative features, or workflows already covered elsewhere.

## Tool-neutral placement

Choose the skill root in this order:

1. `.agents/skills/<skill-name>/SKILL.md` (the open Agent Skills standard directory auto-discovered across Antigravity, Codex, Claude Code, Cursor, OpenCode, Gemini CLI, and GitHub Copilot).
2. An existing repository-declared portable skills directory if the repository already standardizes on one and explicitly keeps it.
3. A location explicitly chosen by the user.

`.agents/skills/` is a cross-tool standard directory, distinct from single-vendor directories (`.cursor/`, `.claude/`, `.opencode/`, `.codex/`). Avoid top-level `skills/` on new bootstraps because major agent runtimes do not auto-discover it, and avoid vendor-specific manifests (such as `.agents/skills.json`) when portable `.agents/skills/` discovery works natively. If `.agents/skills/` or `skills/` collides with application code, ask the user for a tool-neutral path. Do not create `.cursor/`, `.claude/`, `.opencode/`, or `.codex/` unless explicitly approved. Approved vendor adapters must be thin pointers or symlinks to the portable skill, never duplicated copies.

## Invocation routing in `AGENTS.md`

Register every generated skill in root `AGENTS.md` so humans and tools without automatic skill discovery still find it, and recommend enforcing `.agents/skills/` <-> `AGENTS.md` sync in the repository's invariant or lint check when one exists:

```markdown
## Repository Workflows

Before starting a matching task, read and follow the referenced workflow.

| Workflow | Use When | Do Not Use When | Path |
| --- | --- | --- | --- |
| `<name>` | <specific positive trigger> | <nearby negative boundary> | `.agents/skills/<name>/SKILL.md` |
```

## Portable `SKILL.md` shape

State both what the skill does and when to trigger in `description`. High-risk skills should start with `Use ONLY when...` and name the negative boundary. Omit `compatibility` unless the workflow strictly requires a specific tool, runtime, OS, package, or network capability.

- For cross-cutting risk workflows (concurrency, locks, retries, waits, rollbacks, state transitions), write `description` and `Use When` to cover both **adding** and **modifying/removing** those mechanisms across every owning language and layer in the repository (for example backend services, frontend code, and ops scripts) so non-primary layers are not skipped.
- Relative markdown links inside `.agents/skills/<name>/SKILL.md` resolve three levels up to the repository root (`../../../docs/...`).

```markdown
---
name: <lowercase-hyphen-name>
description: Use ONLY when <positive trigger>. <Outcome>. Do not use when <negative boundary>.
metadata:
  audience: software-engineering
  workflow: <specific-workflow>
---

# <Workflow Name>

## Use When
## Do Not Use When
## Read First
## Preconditions
## Design Decision Gate
## State And Ownership
## Workflow
## Validation
## Output
## Stop And Ask
```

Drop empty sections rather than keeping placeholder headers. Link to authoritative docs instead of duplicating facts.

## High-value candidate skills

Evaluate these two candidates against the repository profile before inventing others:

### 1. `design-change`

Appropriate when the repository has substantial module, mutable-state, boundary, or contract complexity and design proposals recur. For small repositories, keep the short decision rule in `AGENTS.md` instead.

### 2. `verify-<app>` (runtime verification skill)

Appropriate when the repository builds a runnable application, service, or CLI/TUI that lacks a scripted way for agents to drive real user paths and capture proof artifacts. Keep it strictly tool-neutral under the chosen skill root (`.agents/skills/verify-<app>/SKILL.md`).

Ground every section in observed repository commands (no placeholders):

- **Launch**: exact build/start command from a clean data directory (including migrations and seed data), plus the real readiness signal (usable state, not just an open port). For short-lived CLIs, build once and run each drive in an isolated PTY or temp directory.
- **Doctor**: one read-only check proving the instance is healthy, right build/version, port owned by this run, and auth valid.
- **Drive**: concrete commands or selectors (prefer stable handles such as ARIA labels, data attributes, route paths, or CLI flags over fragile coordinates).
- **Evidence**: exact artifacts to capture (exit codes, response bodies, logs, DB rows, screenshots) and where they are saved. Require exercising the real user path rather than internal test-only hooks; inspect dry-run behavior instead of trusting its name.
- **Cleanup**: tear down only instances started by this run (never kill by global process name) while preserving proof artifacts.
- **Feature map** (optional `features/README.md` + top 3 to 5 user-facing feature files): how a user reaches each feature, how to drive it, expected end state, and known gotchas.
- **Self-proof**: if safe and non-destructive, execute the generated `verify-<app>` steps end to end once (launch, doctor, one feature, confirm evidence survives cleanup) before handing it over. Otherwise explicitly mark it unverified with the reason.
