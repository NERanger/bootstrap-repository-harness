#!/usr/bin/env python3
"""Zero-dependency unit tests for verify_harness.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_MD = SCRIPTS_DIR.parent / "SKILL.md"
VERIFY_SCRIPT = SCRIPTS_DIR / "verify_harness.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import verify_harness  # noqa: E402


CANONICAL_BULLETS = verify_harness.load_canonical_principles(SKILL_MD)
PRINCIPLES_BLOCK = "## Engineering Principles\n\n" + "\n".join(
    f"- {bullet}" for bullet in CANONICAL_BULLETS
)


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def run_verify(repo_root: Path, *extra_args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(VERIFY_SCRIPT), "--repo-root", str(repo_root), *extra_args],
        capture_output=True,
        text=True,
        check=False,
    )


class VerifyHarnessTest(unittest.TestCase):
    def test_agents_skills_default_and_dot_slash_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root / "docs/guide.md", "# Guide\n")
            write_file(
                root / ".agents/skills/sample/SKILL.md",
                "---\n"
                "name: sample\n"
                "description: Use when testing sample behavior. Do not use for other tasks.\n"
                "---\n\n"
                "# Sample\n\n"
                "See [guide](../../../docs/guide.md).\n",
            )
            write_file(
                root / ".agents/skills/other/SKILL.md",
                "---\n"
                "name: other\n"
                "description: Use when testing dot-slash path normalization. Do not use otherwise.\n"
                "---\n\n"
                "# Other\n",
            )
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Repository Workflows\n\n"
                "| Workflow | Use When | Do Not Use When | Path |\n"
                "| --- | --- | --- | --- |\n"
                "| `sample` | Testing sample | Other | `.agents/skills/sample/SKILL.md` |\n"
                "| `other` | Testing other | Other | `./.agents/skills/other/SKILL.md` |\n",
            )

            proc = run_verify(root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("0 warning(s), 0 failed.", proc.stdout)

    def test_orphan_skill_and_missing_skill_md_in_agents_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(
                root / ".agents/skills/orphan/SKILL.md",
                "---\n"
                "name: orphan\n"
                "description: Use when testing orphan skill detection. Do not use elsewhere.\n"
                "---\n\n"
                "# Orphan\n",
            )
            (root / ".agents/skills/empty").mkdir(parents=True)
            write_file(root / "AGENTS.md", f"# Repo\n\n{PRINCIPLES_BLOCK}\n")

            proc = run_verify(root)
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn(".agents/skills/orphan/SKILL.md: not registered", proc.stdout)
            self.assertIn(".agents/skills/empty: skill directory is missing required 'SKILL.md'.", proc.stdout)

    def test_legacy_skills_dir_warns_unless_explicit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(
                root / "skills/old/SKILL.md",
                "---\n"
                "name: old\n"
                "description: Use when testing legacy skills path warning. Do not use otherwise.\n"
                "---\n\n"
                "# Old\n",
            )
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Repository Workflows\n\n"
                "| Workflow | Use When | Do Not Use When | Path |\n"
                "| --- | --- | --- | --- |\n"
                "| `old` | Legacy test | Other | `skills/old/SKILL.md` |\n",
            )

            warn_proc = run_verify(root)
            self.assertEqual(warn_proc.returncode, 0, warn_proc.stdout + warn_proc.stderr)
            self.assertIn("WARN:", warn_proc.stdout)
            self.assertIn(".agents/skills/", warn_proc.stdout)

            quiet_proc = run_verify(root, "--skill-root", "skills")
            self.assertEqual(quiet_proc.returncode, 0, quiet_proc.stdout + quiet_proc.stderr)
            self.assertIn("0 warning(s), 0 failed.", quiet_proc.stdout)

    def test_broken_relative_link_in_agents_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root / "docs/guide.md", "# Guide\n")
            write_file(
                root / ".agents/skills/sample/SKILL.md",
                "---\n"
                "name: sample\n"
                "description: Use when testing broken relative links. Do not use otherwise.\n"
                "---\n\n"
                "# Sample\n\n"
                "See [bad](../../docs/guide.md).\n",
            )
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Repository Workflows\n\n"
                "| Workflow | Use When | Do Not Use When | Path |\n"
                "| --- | --- | --- | --- |\n"
                "| `sample` | Testing | Other | `.agents/skills/sample/SKILL.md` |\n",
            )

            proc = run_verify(root)
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn("broken relative link '../../docs/guide.md'", proc.stdout)

    def test_skips_gitignored_nested_agents_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            write_file(root / ".gitignore", ".tools/\n")
            write_file(root / "AGENTS.md", f"# Repo\n\n{PRINCIPLES_BLOCK}\n")
            write_file(root / ".tools/dep/AGENTS.md", "Broken [dep](missing.md).\n")

            proc_ignored = run_verify(root)
            self.assertEqual(proc_ignored.returncode, 0, proc_ignored.stdout + proc_ignored.stderr)

            write_file(root / "sub/AGENTS.md", "Broken [sub](missing.md).\n")
            proc_nested = run_verify(root)
            self.assertEqual(proc_nested.returncode, 1, proc_nested.stdout)
            self.assertIn("sub/AGENTS.md: broken relative link 'missing.md'", proc_nested.stdout)

    def test_ignores_application_owned_skills_dir_without_skill_md(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root / "skills/billing/service.py", "x = 1\n")
            write_file(
                root / ".agents/skills/deploy/SKILL.md",
                "---\n"
                "name: deploy\n"
                "description: Use when deploying the app. Do not use for unit tests.\n"
                "---\n\n"
                "# Deploy\n",
            )
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Repository Workflows\n\n"
                "| Workflow | Use When | Do Not Use When | Path |\n"
                "| --- | --- | --- | --- |\n"
                "| `deploy` | Deploying | Unit tests | `.agents/skills/deploy/SKILL.md` |\n",
            )

            proc = run_verify(root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("0 warning(s), 0 failed.", proc.stdout)

    def test_symlinked_skill_pointing_outside_repo_does_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as ext:
            root = Path(tmp)
            ext_skill = Path(ext) / "ext-skill"
            write_file(ext_skill / "references/note.md", "# Note\n")
            write_file(
                ext_skill / "SKILL.md",
                "---\n"
                "name: ext-skill\n"
                "description: Use when testing external symlinks. Do not use otherwise.\n"
                "---\n\n"
                "# Ext\n\n"
                "See [ref](references/note.md).\n",
            )
            (root / ".agents/skills").mkdir(parents=True)
            (root / ".agents/skills/ext-skill").symlink_to(ext_skill)
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Repository Workflows\n\n"
                "| Workflow | Use When | Do Not Use When | Path |\n"
                "| --- | --- | --- | --- |\n"
                "| `ext-skill` | Symlink test | Other | `.agents/skills/ext-skill/SKILL.md` |\n",
            )

            proc = run_verify(root)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("0 warning(s), 0 failed.", proc.stdout)

    def test_enforces_nine_canonical_engineering_principles(self) -> None:
        self.assertEqual(len(CANONICAL_BULLETS), 9)
        eight_bullets = "## Engineering Principles\n\n" + "\n".join(
            f"- {bullet}" for bullet in CANONICAL_BULLETS[:8]
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root / "AGENTS.md", f"# Repo\n\n{eight_bullets}\n")
            proc = run_verify(root)
            self.assertEqual(proc.returncode, 1, proc.stdout)
            self.assertIn("expected 9 canonical bullets", proc.stdout)

    def test_inline_backtick_paths_verified_and_broken_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root / "docs/guide.md", "# Guide\n")
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Notes\n\n"
                "Read `docs/guide.md` and `docs/guide.md#section`.\n"
                "Placeholders like `docs/<name>.md`, `docs/*.md`, and `/api/foo` are ignored.\n\n"
                "```bash\n"
                "echo `docs/fake-in-fence.md`\n"
                "```\n",
            )
            ok_proc = run_verify(root)
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)
            self.assertIn("AGENTS.md: verified 1 inline path(s).", ok_proc.stdout)

            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Notes\n\n"
                "Read `docs/guide.md` and `docs/deleted.md`.\n",
            )
            bad_proc = run_verify(root)
            self.assertEqual(bad_proc.returncode, 1, bad_proc.stdout)
            self.assertIn("AGENTS.md: referenced path 'docs/deleted.md' does not exist.", bad_proc.stdout)

    def test_inline_backtick_paths_skips_gitignored_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            write_file(root / ".gitignore", "dist/\n.mica/\n")
            (root / "dist").mkdir()
            (root / ".mica").mkdir()
            write_file(root / "docs/guide.md", "# Guide\n")
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Notes\n\n"
                "Outputs live at `dist/app.js` and `.mica/logs/app.log`.\n",
            )
            ok_proc = run_verify(root)
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)

            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Notes\n\n"
                "Outputs live at `dist/app.js`, missing doc `docs/missing.md`.\n",
            )
            bad_proc = run_verify(root)
            self.assertEqual(bad_proc.returncode, 1, bad_proc.stdout)
            self.assertIn("AGENTS.md: referenced path 'docs/missing.md' does not exist.", bad_proc.stdout)

    def test_chinese_skill_triggers_accepted_and_missing_negative_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_path = root / ".agents/skills/cn-flow/SKILL.md"
            write_file(
                skill_path,
                "---\n"
                "name: cn-flow\n"
                "description: 本地栈启动流程。\n"
                "---\n\n"
                "# 中文工作流\n\n"
                "## 适用场景\n\n"
                "- 本地调试。\n\n"
                "## 不适用场景\n\n"
                "- 常规单元测试。\n",
            )
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Repository Workflows\n\n"
                "| Workflow | Use When | Do Not Use When | Path |\n"
                "| --- | --- | --- | --- |\n"
                "| `cn-flow` | 本地调试 | 常规单元测试 | `.agents/skills/cn-flow/SKILL.md` |\n",
            )
            ok_proc = run_verify(root)
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)

            write_file(
                skill_path,
                "---\n"
                "name: cn-flow\n"
                "description: 本地栈启动流程。\n"
                "---\n\n"
                "# 中文工作流\n\n"
                "## 适用场景\n\n"
                "- 本地调试。\n",
            )
            bad_proc = run_verify(root)
            self.assertEqual(bad_proc.returncode, 1, bad_proc.stdout)
            self.assertIn("missing negative boundary", bad_proc.stdout)

    def test_referenced_docs_index_links_verified(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_file(root / "docs/guide.md", "# Guide\n")
            write_file(
                root / "docs/README.md",
                "# Docs\n\n- [Guide](guide.md)\n- [Broken](missing.md)\n",
            )
            write_file(
                root / "AGENTS.md",
                f"# Repo\n\n{PRINCIPLES_BLOCK}\n\n"
                "## Docs\n\n"
                "See `docs/README.md` for authority index.\n",
            )
            bad_proc = run_verify(root)
            self.assertEqual(bad_proc.returncode, 1, bad_proc.stdout)
            self.assertIn("docs/README.md: broken relative link 'missing.md'.", bad_proc.stdout)

            write_file(
                root / "docs/README.md",
                "# Docs\n\n- [Guide](guide.md)\n",
            )
            ok_proc = run_verify(root)
            self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)
            self.assertIn("docs/README.md: verified 1 relative link(s).", ok_proc.stdout)


if __name__ == "__main__":
    unittest.main()
