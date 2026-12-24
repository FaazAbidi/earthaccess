from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = REPO_ROOT / "scripts" / "check_ruff_version.py"


def _load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_ruff_version", SCRIPT_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_repo_ruff_versions_match() -> None:
    if not SCRIPT_PATH.exists():
        pytest.skip("Repository scripts directory not present")
    script = _load_script()
    assert script.check_versions(REPO_ROOT) is None


def test_check_versions_detects_mismatch(tmp_path: Path) -> None:
    if not SCRIPT_PATH.exists():
        pytest.skip("Repository scripts directory not present")
    script = _load_script()

    (tmp_path / ".pre-commit-config.yaml").write_text(
        "repos:\n"
        "  - repo: https://github.com/astral-sh/ruff-pre-commit\n"
        "    rev: v0.16.10\n"
        "    hooks:\n"
        "      - id: ruff\n",
        encoding="utf-8",
    )
    (tmp_path / "uv.lock").write_text(
        '[[package]]\nname = "ruff"\nversion = "0.15.20"\n',
        encoding="utf-8",
    )

    error = script.check_versions(tmp_path)
    assert error is not None
    assert "0.16.10" in error
    assert "0.15.20" in error


def test_extract_pre_commit_ruff_version_handles_quotes_and_comments() -> None:
    if not SCRIPT_PATH.exists():
        pytest.skip("Repository scripts directory not present")
    script = _load_script()

    config = (
        "repos:\n"
        "  - repo: https://github.com/pre-commit/pre-commit-hooks\n"
        "    rev: v6.0.0\n"
        "  - repo: https://github.com/astral-sh/ruff-pre-commit  # linter\n"
        '    rev: "v0.15.20"  # pinned\n'
        "    hooks:\n"
        "      - id: ruff\n"
    )
    assert script.extract_pre_commit_ruff_version(config) == "0.15.20"
