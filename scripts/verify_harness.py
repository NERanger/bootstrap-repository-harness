#!/usr/bin/env python3
"""Mechanical validator for repositories bootstrapped with bootstrap-repository-harness."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote


def display_rel(path: Path, repo_root: Path) -> str:
    try:
        return path.relative_to(repo_root).as_posix()
    except ValueError:
        pass
    try:
        return path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()

VENDOR_DIRS = (".cursor", ".claude", ".opencode", ".codex")
SESSION_LEDGERS = ("agents/PLAN.md", "agents/TODO.md", "agents/LOG.md")
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
URL_SCHEMES = ("http://", "https://", "mailto:", "file://", "ftp://", "tel:")
SKIP_GENERATED_SEGMENTS = {"node_modules", "dist", "build", ".venv", "venv", "__pycache__"}
POSITIVE_BODY_MARKERS = ("## use when", "## 适用场景", "## 使用场景", "## 何时使用")
POSITIVE_DESC_MARKERS = ("use when", "use only when", "适用于", "仅在", "何时使用", "当需要")
NEGATIVE_BODY_MARKERS = ("## do not use when", "## 不适用场景", "## 何时不使用", "## 不要用于")
NEGATIVE_DESC_MARKERS = ("do not use", "don't use", "不适用于", "不要用于", "请勿用于", "勿用于")


class Report:
    def __init__(self) -> None:
        self.passes: list[str] = []
        self.warnings: list[str] = []
        self.failures: list[str] = []

    def ok(self, msg: str) -> None:
        self.passes.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def fail(self, msg: str) -> None:
        self.failures.append(msg)

    def print_and_exit_code(self) -> int:
        for msg in self.passes:
            print(f"PASS: {msg}")
        for msg in self.warnings:
            print(f"WARN: {msg}")
        for msg in self.failures:
            print(f"FAIL: {msg}")
        print(
            f"\nSummary: {len(self.passes)} passed, "
            f"{len(self.warnings)} warning(s), {len(self.failures)} failed."
        )
        return 1 if self.failures else 0


def strip_fenced_blocks(text: str) -> str:
    """Replace lines inside markdown fenced code blocks with blank lines."""
    out: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines():
        stripped = line.lstrip()
        if fence_char is None:
            m = re.match(r"^(`{3,}|~{3,})", stripped)
            if m:
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                out.append("")
                continue
            out.append(line)
        else:
            if stripped.startswith(fence_char * fence_len) and not stripped.lstrip(fence_char).strip():
                fence_char = None
                fence_len = 0
            out.append("")
    return "\n".join(out)


def extract_sections(text: str, heading_title: str) -> list[str]:
    """Return bodies of all level-2 sections matching heading_title outside code fences."""
    lines = text.splitlines()
    sections: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    in_section = False
    buf: list[str] = []
    target = heading_title.strip().lower()

    for line in lines:
        stripped = line.lstrip()
        if fence_char is None:
            m_fence = re.match(r"^(`{3,}|~{3,})", stripped)
            if m_fence:
                fence_char = m_fence.group(1)[0]
                fence_len = len(m_fence.group(1))
                if in_section:
                    buf.append(line)
                continue
        else:
            if stripped.startswith(fence_char * fence_len) and not stripped.lstrip(fence_char).strip():
                fence_char = None
                fence_len = 0
            if in_section:
                buf.append(line)
            continue

        m_h = re.match(r"^(#{1,2})\s+(.*?)\s*$", line)
        if m_h:
            level = len(m_h.group(1))
            title = m_h.group(2).strip().lower()
            if in_section:
                sections.append("\n".join(buf).strip())
                buf = []
                in_section = False
            if level == 2 and title == target:
                in_section = True
            continue

        if in_section:
            buf.append(line)

    if in_section:
        sections.append("\n".join(buf).strip())

    return sections


def parse_bullets(block: str) -> tuple[list[str], list[str]]:
    """Parse top-level `- ` bullets and return (normalized_bullets, stray_lines)."""
    bullets: list[list[str]] = []
    stray: list[str] = []
    for raw_line in block.splitlines():
        if not raw_line.strip():
            continue
        if re.match(r"^-\s+", raw_line):
            bullets.append([raw_line[2:].strip()])
        elif bullets and re.match(r"^\s+\S", raw_line):
            bullets[-1].append(raw_line.strip())
        else:
            stray.append(raw_line)
    normalized = [re.sub(r"\s+", " ", " ".join(parts)).strip() for parts in bullets]
    return normalized, stray


def load_canonical_principles(skill_md: Path) -> list[str]:
    text = skill_md.read_text(encoding="utf-8")
    sections = extract_sections(text, "Required durable contract")
    if len(sections) != 1:
        raise ValueError(
            f"Expected 1 '## Required durable contract' section in {skill_md}, found {len(sections)}"
        )
    m = re.search(r"```markdown\s*\n(.*?)\n```", sections[0], re.DOTALL)
    if not m:
        raise ValueError(f"Could not find fenced markdown block in {skill_md}")
    fenced = m.group(1)
    ep_sections = extract_sections(fenced, "Engineering Principles")
    if len(ep_sections) != 1:
        raise ValueError(
            f"Expected 1 '## Engineering Principles' heading inside canonical block in {skill_md}"
        )
    bullets, stray = parse_bullets(ep_sections[0])
    if stray or not bullets:
        raise ValueError(f"Canonical Engineering Principles block in {skill_md} is malformed")
    return bullets


def check_engineering_principles(
    agents_md: Path, canonical: list[str], report: Report
) -> None:
    text = agents_md.read_text(encoding="utf-8")
    sections = extract_sections(text, "Engineering Principles")
    if len(sections) == 0:
        report.fail(f"{agents_md}: missing '## Engineering Principles' section.")
        return
    if len(sections) > 1:
        report.fail(
            f"{agents_md}: found {len(sections)} '## Engineering Principles' sections; expected exactly 1."
        )
        return

    actual, stray = parse_bullets(sections[0])
    if stray:
        report.fail(
            f"{agents_md}: unexpected non-bullet content in '## Engineering Principles': {stray[0]!r}"
        )
        return

    if len(actual) != len(canonical):
        report.fail(
            f"{agents_md}: '## Engineering Principles' has {len(actual)} bullets; "
            f"expected {len(canonical)} canonical bullets."
        )
        return

    mismatches = 0
    for idx, (exp, got) in enumerate(zip(canonical, actual), start=1):
        if exp != got:
            mismatches += 1
            report.fail(
                f"{agents_md}: Engineering Principles bullet #{idx} differs from canonical text.\n"
                f"  expected: {exp}\n"
                f"  actual:   {got}"
            )
    if mismatches == 0:
        report.ok(
            f"{agents_md}: '## Engineering Principles' matches all {len(canonical)} canonical bullets verbatim."
        )


def check_markdown_links(md_file: Path, repo_root: Path, report: Report) -> None:
    text = strip_fenced_blocks(md_file.read_text(encoding="utf-8"))
    checked = 0
    missing: list[str] = []
    for m in MD_LINK_RE.finditer(text):
        raw = m.group(1).strip()
        if not raw:
            continue
        # Strip optional markdown link title: path "title"
        target = raw.split()[0].strip("<>")
        if target.startswith("#") or target.lower().startswith(URL_SCHEMES):
            continue
        if any(ch in target for ch in ("<", ">", "*", "{", "}")):
            continue
        path_part = unquote(target.split("#", 1)[0].split("?", 1)[0])
        if not path_part:
            continue
        checked += 1
        resolved = (md_file.parent / path_part).resolve()
        if not resolved.exists():
            missing.append(target)

    rel = display_rel(md_file, repo_root)
    if missing:
        for item in missing:
            report.fail(f"{rel}: broken relative link '{item}'.")
    else:
        report.ok(f"{rel}: verified {checked} relative link(s).")


def strip_dot_slash(raw_path: str) -> str:
    while raw_path.startswith("./"):
        raw_path = raw_path[2:]
    return raw_path


def git_ignored_paths(repo_root: Path, rel_paths: list[str]) -> set[str]:
    """Return subset of rel_paths ignored by git (empty set outside git repos)."""
    if not rel_paths:
        return set()
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "check-ignore", "--stdin"],
        input="\n".join(rel_paths) + "\n",
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode not in (0, 1):
        return set()
    return {line.strip().rstrip("/") for line in proc.stdout.splitlines() if line.strip()}


def check_inline_paths(md_file: Path, repo_root: Path, report: Report) -> None:
    """Verify inline backtick-quoted repo paths outside fenced code blocks."""
    text = strip_fenced_blocks(md_file.read_text(encoding="utf-8"))
    top_dirs = {p.name for p in repo_root.iterdir() if p.is_dir() and p.name != ".git"}
    candidates: list[str] = []
    seen: set[str] = set()

    for m in INLINE_CODE_RE.finditer(text):
        raw = m.group(1).strip()
        if not raw or " " in raw or "\t" in raw:
            continue
        if raw.startswith(("/", "~", "$", "-", "http://", "https://", "file://", "git@", "#")):
            continue
        if any(
            ch in raw
            for ch in ("*", "<", ">", "{", "}", "|", "?", "[", "]", ":", ";", "=", "(", ")", "'", '"')
        ):
            continue
        path_part = strip_dot_slash(raw.split("#", 1)[0])
        if not path_part or "/" not in path_part:
            continue
        first = path_part.split("/", 1)[0]
        if first not in top_dirs:
            continue
        if path_part not in seen:
            seen.add(path_part)
            candidates.append(path_part)

    verified = 0
    missing_candidates: list[str] = []
    for cand in candidates:
        if (repo_root / cand).exists():
            verified += 1
        elif not any(part in SKIP_GENERATED_SEGMENTS for part in Path(cand).parts):
            missing_candidates.append(cand)

    ignored = git_ignored_paths(repo_root, missing_candidates)
    missing = [cand for cand in missing_candidates if cand.rstrip("/") not in ignored]

    rel = display_rel(md_file, repo_root)
    if missing:
        for item in missing:
            report.fail(f"{rel}: referenced path '{item}' does not exist.")
    else:
        report.ok(f"{rel}: verified {verified} inline path(s).")


def find_referenced_doc_indexes(agents_md: Path, repo_root: Path) -> list[Path]:
    """Return existing documentation index files (e.g. docs/README.md) referenced in AGENTS.md."""
    text = strip_fenced_blocks(agents_md.read_text(encoding="utf-8"))
    resolved_root = repo_root.resolve()
    resolved_agents = agents_md.resolve()
    raw_targets: list[str] = []

    for m in MD_LINK_RE.finditer(text):
        raw = m.group(1).strip()
        if raw:
            raw_targets.append(raw.split()[0].strip("<>"))

    for m in INLINE_CODE_RE.finditer(text):
        raw = m.group(1).strip()
        if raw and " " not in raw and "\t" not in raw:
            raw_targets.append(raw)

    found: dict[Path, Path] = {}
    for target in raw_targets:
        if not target or target.startswith("#") or target.lower().startswith(URL_SCHEMES):
            continue
        if target.startswith(("/", "~", "$", "-", "git@")):
            continue
        if any(
            ch in target
            for ch in ("*", "<", ">", "{", "}", "|", "?", "[", "]", ":", ";", "=", "(", ")", "'", '"')
        ):
            continue
        path_part = strip_dot_slash(unquote(target.split("#", 1)[0].split("?", 1)[0]))
        if not path_part or "/" not in path_part:
            continue
        candidate = (agents_md.parent / path_part).resolve()
        if not candidate.is_file() or candidate == resolved_agents:
            continue
        try:
            rel_to_root = candidate.relative_to(resolved_root)
        except ValueError:
            continue
        if candidate.parent == resolved_root:
            continue
        if candidate.name.lower() in ("readme.md", "index.md"):
            found.setdefault(candidate, repo_root / rel_to_root)

    return sorted(found.values(), key=lambda p: display_rel(p, repo_root))


def parse_workflow_table(agents_md: Path) -> list[str]:
    """Return raw repo-relative path strings listed in '## Repository Workflows'."""
    text = agents_md.read_text(encoding="utf-8")
    sections = extract_sections(text, "Repository Workflows")
    if not sections:
        return []

    body = strip_fenced_blocks(sections[0])
    paths: list[str] = []
    path_col_idx: int | None = None

    for line in body.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if all(re.match(r"^:?-{3,}:?$", c) for c in cells if c):
            continue
        if path_col_idx is None:
            lowered = [c.lower() for c in cells]
            if "path" in lowered:
                path_col_idx = lowered.index("path")
            continue
        if path_col_idx >= len(cells):
            continue
        cell = cells[path_col_idx]
        m_link = MD_LINK_RE.search(cell)
        raw_path = m_link.group(1).strip() if m_link else cell.strip("`").strip()
        if not raw_path or any(ch in raw_path for ch in ("<", ">", "*")):
            continue
        paths.append(strip_dot_slash(raw_path))
    return paths


def parse_frontmatter(skill_md: Path) -> tuple[dict[str, str] | None, str]:
    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, text

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    data: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not m:
            i += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val in (">", ">-", "|", "|-"):
            block: list[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith((" ", "\t")) or not fm_lines[i].strip()):
                block.append(fm_lines[i].strip())
                i += 1
            data[key] = " ".join(part for part in block if part)
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
            val = val[1:-1]
        data[key] = val
        i += 1
    return data, body


def discover_skills(
    repo_root: Path, routed_paths: list[str], explicit_skill_root: str | None
) -> tuple[list[Path], list[Path], list[Path]]:
    found: dict[Path, Path] = {}
    roots: list[Path] = []
    seen_roots: set[Path] = set()
    legacy_root_skills: list[Path] = []

    def add_root(root: Path) -> None:
        logical = Path(os.path.normpath(root))
        resolved = logical.resolve()
        if resolved not in seen_roots:
            seen_roots.add(resolved)
            roots.append(logical)

    if explicit_skill_root:
        add_root(repo_root / explicit_skill_root)
    else:
        agents_skills_root = repo_root / ".agents/skills"
        if agents_skills_root.is_dir():
            add_root(agents_skills_root)
        legacy_root = repo_root / "skills"
        if legacy_root.is_dir():
            legacy_root_skills = sorted(legacy_root.glob("*/SKILL.md"))
            if legacy_root_skills:
                add_root(legacy_root)
        for rel in routed_paths:
            logical = Path(os.path.normpath(repo_root / rel))
            if logical.name == "SKILL.md" and logical.exists():
                found.setdefault(logical.resolve(), logical)
                if logical.parent.parent.is_dir():
                    add_root(logical.parent.parent)

    for root in roots:
        if not root.is_dir():
            continue
        for candidate in sorted(root.glob("*/SKILL.md")):
            found.setdefault(candidate.resolve(), candidate)

    skills = sorted(found.values(), key=lambda p: display_rel(p, repo_root))
    return skills, roots, legacy_root_skills


def check_skills(
    repo_root: Path,
    routed_paths: list[str],
    explicit_skill_root: str | None,
    report: Report,
) -> list[Path]:
    routed_resolved: set[Path] = set()
    routed_ok_count = 0
    for rel in routed_paths:
        target = repo_root / rel
        if not target.exists():
            report.fail(f"AGENTS.md Repository Workflows path does not exist: '{rel}'.")
        else:
            routed_ok_count += 1
            routed_resolved.add(target.resolve())

    skills, scanned_roots, legacy_root_skills = discover_skills(
        repo_root, routed_paths, explicit_skill_root
    )
    if legacy_root_skills and not explicit_skill_root:
        report.warn(
            "Repository skills found under legacy 'skills/'; move them to '.agents/skills/' "
            "for cross-agent auto-discovery (or pass --skill-root skills to silence this warning)."
        )

    missing_skill_md = False
    for root in scanned_roots:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            if child.is_dir() and not child.name.startswith(".") and not (child / "SKILL.md").is_file():
                missing_skill_md = True
                report.fail(f"{display_rel(child, repo_root)}: skill directory is missing required 'SKILL.md'.")

    if not skills:
        if routed_paths:
            if routed_ok_count == len(routed_paths) and not missing_skill_md:
                report.ok("Repository Workflows paths verified.")
        elif not missing_skill_md:
            report.ok("No repository skills present (zero skills is valid).")
        return []

    skills_ref = shutil.which("skills-ref")
    for skill_md in skills:
        rel = display_rel(skill_md, repo_root)
        fm, body = parse_frontmatter(skill_md)
        if fm is None:
            report.fail(f"{rel}: missing or unclosed YAML frontmatter.")
            continue

        name = fm.get("name", "").strip()
        desc = fm.get("description", "").strip()
        if not name:
            report.fail(f"{rel}: frontmatter missing 'name'.")
        elif not SKILL_NAME_RE.match(name):
            report.fail(f"{rel}: frontmatter name '{name}' must be lowercase hyphenated.")
        elif name != skill_md.parent.name:
            report.fail(
                f"{rel}: frontmatter name '{name}' does not match directory '{skill_md.parent.name}'."
            )

        if not desc:
            report.fail(f"{rel}: frontmatter missing 'description'.")

        body_no_fence = strip_fenced_blocks(body)
        lower_body = body_no_fence.lower()
        lower_desc = desc.lower()
        has_positive = any(m in lower_body for m in POSITIVE_BODY_MARKERS) or any(
            m in lower_desc for m in POSITIVE_DESC_MARKERS
        )
        has_negative = any(m in lower_body for m in NEGATIVE_BODY_MARKERS) or any(
            m in lower_desc for m in NEGATIVE_DESC_MARKERS
        )
        if not has_positive:
            report.fail(
                f"{rel}: missing positive trigger ('## Use When' / '## 适用场景' or trigger phrase in description)."
            )
        if not has_negative:
            report.fail(
                f"{rel}: missing negative boundary ('## Do Not Use When' / '## 不适用场景' or negative boundary in description)."
            )

        if skill_md.resolve() not in routed_resolved:
            report.fail(f"{rel}: not registered in root AGENTS.md '## Repository Workflows' table.")

        if skills_ref:
            proc = subprocess.run(
                [skills_ref, "validate", str(skill_md.parent)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                detail = (proc.stderr or proc.stdout).strip()
                report.fail(f"{rel}: skills-ref validation failed: {detail}")
            else:
                report.ok(f"{rel}: passed skills-ref validation.")

        check_markdown_links(skill_md, repo_root, report)
        try:
            is_inside_repo = skill_md.resolve().is_relative_to(repo_root.resolve())
        except ValueError:
            is_inside_repo = False
        if is_inside_repo:
            check_inline_paths(skill_md, repo_root, report)

    if not skills_ref:
        report.ok(f"Checked {len(skills)} repository skill(s) (skills-ref not installed; skipped optional check).")
    return skills


def git_changed_paths(repo_root: Path) -> tuple[bool, set[str]]:
    """Return (is_git_repo, set of repo-relative paths that are added/untracked/modified)."""
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return False, set()
    status = subprocess.run(
        ["git", "-C", str(repo_root), "status", "--porcelain", "-uall"],
        capture_output=True,
        text=True,
        check=False,
    )
    changed: set[str] = set()
    for line in status.stdout.splitlines():
        if len(line) < 4:
            continue
        code = line[:2]
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        if code[0] in ("A", "?") or code[1] in ("?",):
            changed.add(path.rstrip("/"))
    return True, changed


def check_forbidden_artifacts(
    repo_root: Path, allowed_vendor_dirs: set[str], report: Report
) -> None:
    is_git, new_paths = git_changed_paths(repo_root)

    for vdir in VENDOR_DIRS:
        if vdir in allowed_vendor_dirs:
            continue
        full = repo_root / vdir
        if not full.exists():
            continue
        newly_added = any(p == vdir or p.startswith(f"{vdir}/") for p in new_paths)
        if is_git and newly_added:
            report.fail(
                f"Unapproved vendor directory '{vdir}/' was newly created. "
                "Remove it or pass --allow-vendor-dirs if explicitly approved."
            )
        else:
            report.warn(
                f"Vendor directory '{vdir}/' exists in repository (pre-existing or non-git); "
                "verify it was not introduced by this bootstrap."
            )

    for ledger in SESSION_LEDGERS:
        full = repo_root / ledger
        if not full.exists():
            continue
        if not is_git or ledger in new_paths:
            report.fail(f"Persistent agent session ledger detected: '{ledger}'.")
        else:
            report.warn(f"Pre-existing session ledger '{ledger}' present in repository.")

    if not any("vendor directory" in m.lower() for m in report.failures):
        report.ok("No unapproved newly created vendor directories detected.")


def find_nested_agents_md(repo_root: Path, root_agents: Path) -> list[Path]:
    """Return nested AGENTS.md files, skipping gitignored or hidden/tool directories."""
    proc = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0:
        ls = subprocess.run(
            [
                "git",
                "-C",
                str(repo_root),
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "--",
                ":(glob)**/AGENTS.md",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if ls.returncode == 0:
            found: set[Path] = set()
            for line in ls.stdout.splitlines():
                rel = line.strip()
                if not rel:
                    continue
                candidate = (repo_root / rel).resolve()
                if candidate.is_file() and candidate != root_agents:
                    found.add(candidate)
            return sorted(found)

    skip_dirs = {".git", ".tools", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}
    nested_files: list[Path] = []
    for nested in sorted(repo_root.rglob("AGENTS.md")):
        if nested.resolve() == root_agents:
            continue
        rel_parts = nested.relative_to(repo_root).parts[:-1]
        if any(part in skip_dirs or part.startswith(".") for part in rel_parts):
            continue
        nested_files.append(nested)
    return nested_files


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify a repository bootstrapped by bootstrap-repository-harness."
    )
    parser.add_argument(
        "--repo-root",
        required=True,
        help="Path to the repository root containing AGENTS.md.",
    )
    parser.add_argument(
        "--skill-root",
        default=None,
        help="Optional repo-relative path to the portable skills directory.",
    )
    parser.add_argument(
        "--allow-vendor-dirs",
        default="",
        help="Comma-separated list of user-approved vendor directories (e.g. .cursor,.claude).",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    skill_md = Path(__file__).resolve().parent.parent / "SKILL.md"
    report = Report()

    if not repo_root.is_dir():
        report.fail(f"Repository root does not exist or is not a directory: {repo_root}")
        return report.print_and_exit_code()

    try:
        canonical = load_canonical_principles(skill_md)
    except ValueError as exc:
        report.fail(str(exc))
        return report.print_and_exit_code()

    agents_md = repo_root / "AGENTS.md"
    if not agents_md.is_file():
        report.fail(f"Root AGENTS.md not found at {agents_md}")
        return report.print_and_exit_code()

    check_engineering_principles(agents_md, canonical, report)
    check_markdown_links(agents_md, repo_root, report)
    check_inline_paths(agents_md, repo_root, report)

    for doc_index in find_referenced_doc_indexes(agents_md, repo_root):
        check_markdown_links(doc_index, repo_root, report)
        check_inline_paths(doc_index, repo_root, report)

    for nested in find_nested_agents_md(repo_root, agents_md.resolve()):
        check_markdown_links(nested, repo_root, report)
        check_inline_paths(nested, repo_root, report)

    routed_paths = parse_workflow_table(agents_md)
    check_skills(repo_root, routed_paths, args.skill_root, report)

    allowed_vendors = {v.strip().rstrip("/") for v in args.allow_vendor_dirs.split(",") if v.strip()}
    check_forbidden_artifacts(repo_root, allowed_vendors, report)

    return report.print_and_exit_code()


if __name__ == "__main__":
    sys.exit(main())
