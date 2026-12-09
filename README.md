# bootstrap-repository-harness

**Upstream source:** [NERanger/bootstrap-repository-harness](https://github.com/NERanger/bootstrap-repository-harness) — latest updates, issues, and contributions.

An Agent Skill that turns a software repository into a durable, tool-neutral development contract.

Use it once when bootstrapping, migrating, or rebuilding a repository's `AGENTS.md`, authoritative documentation, and portable repository skills. After bootstrap succeeds, routine development follows the generated repository files rather than loading this skill again.

## What it produces

- **Root `AGENTS.md`**: concise repository router containing the verbatim 9-bullet `## Engineering Principles` block, document authority order, design decision gate, verified safe default commands, and workflow routing table.
- **Focused authoritative docs**: only the source-of-truth documents supported by real repository behavior (module boundaries, 14-field state ownership tables, contracts, testing gates), separated from plans and historical records.
- **Portable repository skills** (optional, zero is valid): conditional multi-step workflows under a tool-neutral path such as `.agents/skills/<name>/SKILL.md`, including `design-change`, `mechanism-change`, or runtime verification (`verify-<app>`) when justified.
- **Human design decision gate**: stops and asks before encoding changes to module decomposition, mutable state ownership, architectural boundaries, or public/internal contracts.

## Repository layout

| Path | Role |
| --- | --- |
| [SKILL.md](SKILL.md) | Main skill entrypoint, canonical `## Engineering Principles` contract, workflow, and gates |
| [references/design-decision-gate.md](references/design-decision-gate.md) | Trigger conditions for design changes and the 8-item consolidated decision packet |
| [references/authoritative-docs.md](references/authoritative-docs.md) | Diataxis mode rules plus module, state ownership, boundary, and contract doc schemas |
| [references/portable-skills.md](references/portable-skills.md) | Qualification rules, tool-neutral placement, routing table format, `design-change`, `mechanism-change`, and `verify-<app>` |
| [scripts/verify_harness.py](scripts/verify_harness.py) | Zero-dependency Python 3 validator that checks bootstrapped repositories mechanically |
| [scripts/test_verify_harness.py](scripts/test_verify_harness.py) | Zero-dependency Python `unittest` suite for `verify_harness.py` |

## Installation

Clone this repository and link (or copy) it into your agent's skills directory:

```bash
git clone git@github.com:NERanger/bootstrap-repository-harness.git ~/repo/bootstrap-repository-harness
```

Example target directories:

```bash
# Codex (shared agents skills directory)
ln -s ~/repo/bootstrap-repository-harness ~/.agents/skills/bootstrap-repository-harness

# OpenCode
ln -s ~/repo/bootstrap-repository-harness ~/.config/opencode/skills/bootstrap-repository-harness

# Antigravity / Gemini
ln -s ~/repo/bootstrap-repository-harness ~/.gemini/config/skills/bootstrap-repository-harness

# Devin
ln -s ~/repo/bootstrap-repository-harness ~/.config/devin/skills/bootstrap-repository-harness
```

Replace `ln -s` with `cp -a` if your environment requires standalone copies instead of symlinks.

## Usage

Invoke the skill inside the repository you want to bootstrap (for example `/bootstrap-repository-harness` or `$bootstrap-repository-harness`).

Do not invoke this skill for ordinary feature work, bug fixes, refactors, code reviews, or small single-rule edits after the repository contract is current.

## Mechanical validator

Run `scripts/verify_harness.py` against any bootstrapped repository to verify structural invariants mechanically:

```bash
python3 scripts/verify_harness.py --repo-root /path/to/target-repo
```

Run the validator's regression tests with:

```bash
python3 -m unittest discover -s scripts -p "test_*.py"
```

Optional flags:

- `--skill-root <rel-path>`: check a custom repo-relative portable skills directory.
- `--allow-vendor-dirs <csv>`: allow specific user-approved vendor directories (for example `.cursor,.claude`).

What the validator checks:

1. Root `AGENTS.md` contains one `## Engineering Principles` section matching all nine canonical bullets parsed directly from [SKILL.md](SKILL.md).
2. Relative markdown links and inline backtick-quoted repository file paths (skipping fenced code blocks and gitignored/generated outputs) in root `AGENTS.md`, non-ignored nested `AGENTS.md` files (skipping gitignored/tool directories), referenced documentation indexes (e.g., `docs/README.md`), and generated `SKILL.md` files resolve to existing paths.
3. Generated repository skills under `.agents/skills/` (scanned by default; warns on legacy top-level `skills/` unless `--skill-root` is set) have valid YAML frontmatter (`name` matching directory, non-empty `description`), positive and negative invocation boundaries (supporting English and localized headings/phrases), non-missing `SKILL.md` in skill subdirectories, and entries in `AGENTS.md`'s `## Repository Workflows` table. Runs `skills-ref` automatically if installed.
4. No unapproved newly created vendor directories (`.cursor/`, `.claude/`, `.opencode/`, `.codex/`) or persistent agent session ledgers (`agents/PLAN.md`, `agents/TODO.md`, `agents/LOG.md`) were introduced.
