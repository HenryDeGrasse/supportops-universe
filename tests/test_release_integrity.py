from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def test_local_markdown_links_resolve() -> None:
    markdown_files = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
    link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    missing: list[str] = []

    for markdown_file in markdown_files:
        for match in link_pattern.finditer(markdown_file.read_text()):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = target.split("#", 1)[0]
            if not target_path:
                continue
            resolved = (markdown_file.parent / target_path).resolve()
            if not resolved.exists():
                missing.append(f"{markdown_file.relative_to(ROOT)} -> {target}")

    assert missing == []


def test_all_shell_scripts_are_executable_and_syntax_valid() -> None:
    scripts = sorted((ROOT / "scripts").rglob("*.sh"))
    assert scripts
    for script in scripts:
        subprocess.run(["bash", "-n", str(script)], check=True)
        if script.parent == ROOT / "scripts":
            assert script.stat().st_mode & 0o111, f"{script.relative_to(ROOT)} is not executable"


def test_full_check_validates_ci_workflow_yaml() -> None:
    check = (ROOT / "scripts" / "check.sh").read_text()
    assert "Path(\".github/workflows\").glob(\"*.y*ml\")" in check
    assert "yaml.safe_load" in check
    assert check.index("yaml.safe_load") < check.index("uv run ruff check .")


def test_full_check_bootstraps_env_before_pytest() -> None:
    check = (ROOT / "scripts" / "check.sh").read_text()
    release_check = (ROOT / "scripts" / "release_check.sh").read_text()

    assert "[[ ! -f .env && -f .env.example ]]" in check
    assert "cp .env.example .env" in check
    assert check.index("cp .env.example .env") < check.index("uv run pytest")

    assert "[[ ! -f .env && -f .env.example ]]" in release_check
    assert "cp .env.example .env" in release_check
    assert release_check.index("cp .env.example .env") < release_check.index(
        "uv run supportops acceptance-status --strict-env"
    )


def test_full_check_validates_installed_wheel_suite_loading() -> None:
    check = (ROOT / "scripts" / "check.sh").read_text()
    assert "uv build --wheel" in check
    assert "uv pip install --python" in check
    assert '"$WHEEL_INSTALL_DIR/venv/bin/supportops" validate-suite --suite smoke_5' in check
    assert 'len(list_tasks("support_v0")) != 50' in check
    assert 'validate_suite("support_v0").passed' in check
    assert 'len(list_tasks("deep_10")) != 10' in check
    assert 'validate_suite("deep_10").passed' in check
    assert "PASS installed wheel suite loading" in check
    assert check.index("uv build --wheel") < check.index("uv pip install --python")
    assert check.index("uv pip install --python") < check.index("docker compose config")
