"""Verify that the ruff version in .pre-commit-config.yaml matches uv.lock.

Invoked as a local pre-commit hook so `uv run ruff` and the `ruff-pre-commit`
hook cannot silently drift apart. Uses only the Python standard library so it
runs offline in `pre-commit.ci` as well as locally.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

_RUFF_REPO_RE = re.compile(
    r"^\s*-\s*repo:\s*https://github\.com/astral-sh/ruff-pre-commit\s*(?:#.*)?$"
    r"(?P<block>(?:\n(?!\s*-\s*repo:).*)*)",
    re.MULTILINE,
)
_REV_RE = re.compile(
    r"""^\s*rev:\s*["']?v?(?P<version>[^\s"'#]+)["']?\s*(?:#.*)?$""",
    re.MULTILINE,
)


def extract_pre_commit_ruff_version(config_text: str) -> str:
    """Return the ruff-pre-commit hook version (without a leading 'v')."""
    repo_match = _RUFF_REPO_RE.search(config_text)
    if repo_match is None:
        msg = "Could not find astral-sh/ruff-pre-commit in .pre-commit-config.yaml"
        raise ValueError(msg)

    rev_match = _REV_RE.search(repo_match.group("block"))
    if rev_match is None:
        msg = "Could not find rev for astral-sh/ruff-pre-commit in .pre-commit-config.yaml"
        raise ValueError(msg)

    return rev_match.group("version")


def extract_lockfile_ruff_version(lock_text: str) -> str:
    """Return the locked ruff package version from uv.lock."""
    data = tomllib.loads(lock_text)
    for package in data.get("package", []):
        if package.get("name") == "ruff" and "version" in package:
            return str(package["version"])

    msg = "Could not find ruff package in uv.lock"
    raise ValueError(msg)


def check_versions(root: Path = REPO_ROOT) -> str | None:
    """Return an error message if pre-commit and uv.lock ruff versions differ."""
    pre_commit_config = (root / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    uv_lock = (root / "uv.lock").read_text(encoding="utf-8")

    pre_commit_version = extract_pre_commit_ruff_version(pre_commit_config)
    lockfile_version = extract_lockfile_ruff_version(uv_lock)

    if pre_commit_version != lockfile_version:
        return (
            "ruff version mismatch between .pre-commit-config.yaml and uv.lock:\n"
            f"  .pre-commit-config.yaml (ruff-pre-commit): {pre_commit_version}\n"
            f"  uv.lock (ruff):                            {lockfile_version}\n\n"
            "Update `ruff` in pyproject.toml and run `uv lock --upgrade-package ruff`\n"
            "(or update `ruff-pre-commit` in .pre-commit-config.yaml) so both match.\n"
        )

    return None


def main() -> int:
    """Run the ruff version check against the repository root."""
    error = check_versions()
    if error is not None:
        sys.stderr.write(error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
